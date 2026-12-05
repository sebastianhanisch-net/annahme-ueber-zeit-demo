"""Auswertungen der App und die Verdikte (reine Funktionen: (Art, Text)).

Alle Verluste sind Verluste des erwarteten Erlöses je Abfahrt in Prozent der zeitabhängigen DP desselben Ankunftsprozesses (mit richtiger Prognose).
Ein Prognosefehler wirkt auf alles, was aus der Prognose gerechnet wird (Niveaus, Paarsuche, Neurechnen, DP-Politik); bewertet wird auf der Wahrheit."""

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

import aaz_constants as K
import aaz_dp as DP
import aaz_folge as F
import aaz_profil as P
import aaz_regeln as R
import aaz_welt as W
import aaz_werte as V
from aaz_format import niveaus, z

TABELLEN = Path(__file__).resolve().parent / "aaz_tabellen.json"
SCHWELLE = 0.1            # Prozentpunkte: darunter gilt ein Unterschied in den Verdikten als keiner

NEU_NAMEN = {1: "einmal", 2: "2-mal", 4: "4-mal", 8: "8-mal", 0: "je Periode"}
REGEL_NAMEN = {
    "dp_glaube": "DP-Politik der Prognose",
    "neu": "EMSR-b je Periode neu",
    "abg_theft": "bestgewählt, Theft",
    "abg_grenze": "bestgewählt, Buchungsgrenzen",
    "emsr_grenze": "EMSR-b fest, Buchungsgrenzen",
    "emsr_theft": "EMSR-b fest, Theft",
    "kein": "gar kein Schutz",
}
VERDIKT_NAMEN = {
    "neu": "das Neurechnen",
    "abg_theft": "das bestgewählte Theft-Paar",
    "abg_grenze": "das bestgewählte Buchungsgrenzen-Paar",
    "emsr_grenze": "EMSR-b fest als Buchungsgrenzen",
    "emsr_theft": "EMSR-b fest in der Theft-Lesart",
    "kein": "gar kein Schutz",
}


@dataclass(frozen=True)
class Einstellung:
    mischung: float = K.MISCH_STD
    reihenfolge: str = P.BILLIG_ZUERST
    C: int = K.C_STD
    last: float = K.LAST_STD          # erwartete Nachfrage in Prozent der Plätze
    p2: int = K.P2_STD
    p3: int = K.P3_STD
    fehler: int = 0
    seed: int = K.SEED_STD


def aufgabe(s: Einstellung) -> W.Aufgabe:
    return W.familie(s.C, s.last / 100.0, s.p2, s.p3)


def profile(s: Einstellung) -> tuple:
    """(Aufgabe, wahres Profil, geglaubtes Profil)."""
    a = aufgabe(s)
    p = a.profil(s.mischung, s.reihenfolge)
    return a, p, P.mit_prognosefehler(p, s.fehler)


# --- Hauptansicht ------------------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Analyse:
    aufgabe: W.Aufgabe
    werte: V.Werte
    folge: tuple
    theft: F.Verlauf
    grenze: F.Verlauf
    neu: F.Verlauf
    dp: F.Verlauf

    def abweichungen(self) -> list:
        """Perioden, in denen die beiden Lesarten verschieden entscheiden."""
        return [t for t, (a, b) in enumerate(zip(self.theft.angenommen, self.grenze.angenommen)) if a != b]


def analysiere(s: Einstellung) -> Analyse:
    a, p, g = profile(s)
    w = V.bewerte(a.preise, p, g, a.C)
    folge = F.ziehe_folge(p, s.seed)
    y = w.niveaus_emsr
    dp = DP.loese(a.preise, g, a.C)
    return Analyse(
        a, w, tuple(folge),
        F.spiele_theft(folge, a.preise, a.C, y),
        F.spiele_grenze(folge, a.preise, a.C, y),
        F.spiele_neu(folge, a.preise, a.C, R.niveaus_je_periode(a.preise, g, a.C, 0)),
        F.spiele_dp(folge, a.preise, a.C, dp.werte),
    )


# --- Experiment 1: Mischung --------------------------------------------------------------------------------------------------------------------

def kurve_mischung(s: Einstellung, mischungen=K.KURVE_MISCHUNGEN) -> list:
    """Verlust ohne Schutz, Theft und Buchungsgrenzen je Mischung (Reihenfolge, Aufgabe und Prognosefehler wie eingestellt)."""
    a = aufgabe(s)
    out = []
    for m in mischungen:
        p = a.profil(m, s.reihenfolge)
        g = P.mit_prognosefehler(p, s.fehler)
        opt = DP.loese(a.preise, p, a.C).wert
        y = R.niveaus_emsr(a.preise, g, a.C)
        out.append({"mischung": m, "niveaus": y,
                    "kein": DP.verlust_prozent(opt, R.wert_theft(a.preise, p, a.C, (0, 0))),
                    "emsr_theft": DP.verlust_prozent(opt, R.wert_theft(a.preise, p, a.C, y)),
                    "emsr_grenze": DP.verlust_prozent(opt, R.wert_grenze(a.preise, p, a.C, y))})
    return out


# --- Experiment 2: bestes Paar -----------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Flaeche:
    """Verlust jedes Niveaupaars auf dem wahren Modell; Matrix [y1, y2] mit NaN für y2 < y1."""
    theft: np.ndarray
    grenze: np.ndarray
    paar_theft: tuple
    paar_grenze: tuple
    emsr: tuple


def flaeche(s: Einstellung) -> Flaeche:
    a, p, _ = profile(s)
    opt = DP.loese(a.preise, p, a.C).wert
    ab = V.abstimmen(a.preise, p, a.C)
    th, gr = (np.full((a.C + 1, a.C + 1), np.nan) for _ in range(2))
    i, j = ab.paare[:, 0], ab.paare[:, 1]
    th[i, j] = 100.0 * (opt - ab.theft) / opt
    gr[i, j] = 100.0 * (opt - ab.grenze) / opt
    return Flaeche(th, gr, ab.paar_theft, ab.paar_grenze, R.niveaus_emsr(a.preise, p, a.C))


# --- Experiment 3: Neurechnen ------------------------------------------------------------------------------------------------------------------

def neu_daten(s: Einstellung) -> dict:
    a, p, g = profile(s)
    return V.neurechnen(a.preise, p, g, a.C)


def neu_zeitplan(s: Einstellung, R_: int) -> list:
    """Die Zeitpunkte des Neurechnens und die dann gerechneten EMSR-b-Niveaus."""
    a, _, g = profile(s)
    return [{"periode": t, "niveaus": R.niveaus_emsr(a.preise, g, a.C, t)} for t in R.abschnitts_starts(a.T, R_)]


# --- Experiment 4: falsche Prognose ------------------------------------------------------------------------------------------------------------

def prognose_zeile(s: Einstellung) -> dict:
    """Verluste aller Regeln bei dem Prognosefehler der Einstellung."""
    a, p, g = profile(s)
    w = V.bewerte(a.preise, p, g, a.C)
    out = V.verluste(w)
    out["neu"] = out.pop("neu_theft")
    out.pop("neu_grenze")
    return out


def prognose_tabelle(s: Einstellung, fehler=V.FEHLER_STUFEN) -> dict:
    return {e: prognose_zeile(Einstellung(**{**s.__dict__, "fehler": e})) for e in fehler}


# --- Experiment 5: Raster ----------------------------------------------------------------------------------------------------------------------

def lade_tabellen() -> dict:
    return json.loads(TABELLEN.read_text(encoding="utf-8"))


def raster_auswahl(tab: dict, stufe: str, last: str = "alle", abstand: str = "alle") -> list:
    """Zeilen des Rasters (Dicts je Aufgabe) nach Mischungsstufe, Last und Preis der billigsten Klasse."""
    teil = tab["raster1"]
    spalten = teil["spalten"]
    lo, hi = K.LAST_FILTER[last]
    plo, phi = K.PREIS_FILTER[abstand]
    out = []
    for (c, _p2, p3, last_, _t), werte in zip(teil["aufgaben"], teil["zeilen"][stufe]):
        if lo <= last_ < hi and plo <= p3 / 1000.0 < phi:
            out.append({"C": c, "last": last_, "p3": p3, **dict(zip(spalten, werte))})
    return out


def raster_zaehlungen(zeilen: list) -> tuple:
    """(Zahl der Aufgaben, Theft schlechter als kein Schutz, Buchungsgrenzen schlechter als kein Schutz) für die berechneten EMSR-b-Niveaus."""
    return (len(zeilen),
            sum(z_["emsr_theft"] > z_["kein"] for z_ in zeilen),
            sum(z_["emsr_grenze"] > z_["kein"] for z_ in zeilen))


def raster_kennzahlen(zeilen: list, regel: str) -> dict:
    if not zeilen:
        return {"median": None, "p95": None, "anteil_ueber1": None}
    a = np.array([z_[regel] for z_ in zeilen])
    return {"median": float(np.median(a)), "p95": float(np.quantile(a, 0.95)), "anteil_ueber1": float(100.0 * (a > 1.0).mean())}


# --- Sätze aus dem Raster ----------------------------------------------------------------------------------------------------------------------
# Kriterium (i) aus tools/aaz_make_tables.py: Ein Median steht nur dann als eine Zahl im Text, wenn die Gegenprobe (Raster 8002) um höchstens 0,3 Punkte
# abweicht, sonst als Band. Die Zählungen stammen aus Raster 8001. Dass die Richtung jeder Aussage in beiden Rastern gilt, prüft tests/test_claims.py.

BAND_AB = 0.3


def band(a: float, b: float, stellen: int = 1) -> str:
    """Median aus Raster 8001 (a) mit der Gegenprobe aus 8002 (b): eine Zahl oder ein Band."""
    if abs(a - b) <= BAND_AB:
        return z(a, stellen)
    return f"{z(min(a, b), stellen)} bis {z(max(a, b), stellen)}"


def _median(tab: dict, stufe: str, regel: str) -> str:
    return band(tab["raster1"]["stufen"][stufe][regel]["median"], tab["raster2"]["stufen"][stufe][regel]["median"])


def satz_raster_lesart(tab: dict) -> str:
    n = tab["raster1"]["n"]
    zl = tab["raster1"]["stufen"]["1"]["zaehlungen"]
    return (f"**{n} Zufallsaufgaben, gleichmäßige Mischung, richtige Prognose:** Die berechneten EMSR-b-Niveaus verlieren im Median "
            f"{_median(tab, '1', 'emsr_theft')} % in der Theft-Lesart und {_median(tab, '1', 'emsr_grenze')} % als Buchungsgrenzen, gar kein Schutz "
            f"{_median(tab, '1', 'kein')} %. In {zl['theft_schlechter_als_kein']} der {n} Aufgaben ist die Theft-Lesart schlechter als gar kein Schutz, die "
            f"Buchungsgrenze in {zl['grenze_schlechter_als_kein']}. Gegenfall billig zuerst: Dort haben beide Lesarten in jeder der {n} Aufgaben "
            f"denselben Erwartungswert. Bei teuer zuerst ist gar kein Schutz in {tab['raster1']['stufen']['teuer']['zaehlungen']['kein_optimal']} "
            f"von {n} Aufgaben optimal.")


def satz_raster_abstimmen(tab: dict) -> str:
    n = tab["raster1"]["n"]
    voll = tab["raster1"]["stufen"]["1"]["zaehlungen"]
    viertel = tab["raster1"]["stufen"]["0.25"]["zaehlungen"]
    k = voll["abg_grenze_besser"]
    return (f"**Die Lesart ist kein Rang.** In den {n} Zufallsaufgaben bei gleichmäßiger Mischung liegt mit dem je Aufgabe bestgewählten Paar (je Lesart "
            f"Vollsuche, richtige Prognose) die Theft-Lesart im Median vorn: {_median(tab, '1', 'abg_theft')} gegen {_median(tab, '1', 'abg_grenze')} %. Um mehr als 0,1 "
            f"Punkte besser ist sie in {voll['abg_theft_besser']} Aufgaben, die Buchungsgrenze in {'keiner' if k == 0 else k}. Bei Mischung 0,25 ist die "
            f"Buchungsgrenze in {viertel['abg_grenze_besser']} Aufgaben besser, die Theft-Lesart in {viertel['abg_theft_besser']}.")


def satz_raster_neu(tab: dict) -> str:
    n = tab["raster1"]["n"]
    zl = tab["raster1"]["stufen"]["1"]["zaehlungen"]
    return (f"**{n} Zufallsaufgaben, gleichmäßige Mischung, richtige Prognose:** Je Periode neu gerechnet liegt der Median bei "
            f"{_median(tab, '1', 'neu_periode')} %. Öfter ist nicht in jeder Aufgabe besser: Unter 1, 2, 4 und 8 Berechnungen verliert ein selteneres "
            f"Neurechnen in {zl['seltener_besser_theft']} Aufgaben (Theft) bzw. {zl['seltener_besser_grenze']} Aufgaben (Buchungsgrenzen) um mehr als "
            "0,1 Punkte weniger als ein häufigeres.")


def kleinster_vorsprung(tab: dict, raster: str, stufe: str = "1") -> float:
    """Kleinster Median der Differenz (feste Regel minus Neurechnen) über die vier festen Regeln und alle gemessenen Prognosefehler."""
    return min(e[regel]["median_minus_neu"] for e in tab[raster]["fehler"][stufe].values()
               for regel in ("emsr_theft", "emsr_grenze", "abg_theft", "abg_grenze"))


def satz_raster_prognose(tab: dict) -> str:
    n = tab["raster1"]["n"]
    f = tab["raster1"]["fehler"]
    vorsprung = min(kleinster_vorsprung(tab, "raster1"), kleinster_vorsprung(tab, "raster2"))
    return (f"**{n} Zufallsaufgaben:** Bei gleichmäßiger Mischung liegt das Neurechnen bei −20, −10, +10 und +20 % im Median vor jeder der vier "
            f"festen Regeln mit Niveaus (Median der Differenz je Aufgabe mindestens {z(math.floor(vorsprung * 10) / 10, 1)} Punkte). **Gegenfälle:** Bei 20 % zu niedriger "
            f"Prognose verliert das Neurechnen mehr als die feste Theft-Lesart (um über 0,1 Punkte) bei Mischung 0,5 in "
            f"{f['0.5']['-20']['emsr_theft']['neu_schlechter']} und bei Mischung 0,25 in {f['0.25']['-20']['emsr_theft']['neu_schlechter']} "
            "Aufgaben. Plausibler Grund: Die Theft-Lesart schützt zu viel, die zu niedrige Prognose rechnet kleinere Niveaus; zwei Fehler heben sich "
            "teilweise auf, ein Rezept ist das nicht. Bei billig zuerst liegt der Median der Differenz zu den festen Buchungsgrenzen bei allen vier "
            f"Fehlern bei 0,0 Punkten: Neurechnen hilft dort nicht gegen die falsche Prognose. Die DP-Politik derselben Prognose ist bei gleichmäßiger "
            f"Mischung und 20 % zu niedrig in {f['1']['-20']['dp_glaube']['besser_als_neu']} Aufgaben besser als das Neurechnen, bei 20 % zu hoch "
            f"in {f['1']['20']['dp_glaube']['schlechter_als_neu']} Aufgaben schlechter.")


def satz_kurve(tab: dict) -> str:
    """Falsche Buchungskurve bei richtigen Summen (Kriterium (k): nur Mediane). Ohne senkrechte Striche, damit der Satz in eine Tabellenzelle passt."""
    def m(fall, regel):
        return band(tab["raster1"]["kurve"][fall][regel]["median"], tab["raster2"]["kurve"][fall][regel]["median"])

    klein = max(tab[r]["kurve"]["0->0.5"]["emsr_grenze"]["median"] for r in ("raster1", "raster2"))
    return (f"Experiment 4 lässt die Kurve richtig. Gemessen in {tab['raster1']['n']} Zufallsaufgaben (Median des Verlusts; Summen richtig, Mischung "
            f"falsch): Bei wahrer Mischung 0,5 und geglaubter 1 verliert das Neurechnen {m('0.5->1', 'neu_periode')} %, die festen Buchungsgrenzen "
            f"{m('0.5->1', 'emsr_grenze')} %; bei wahr 0 (billig zuerst) und geglaubt 0,5 verliert es {m('0->0.5', 'neu_periode')} %, die festen "
            f"Niveaus {'unter 0,1' if klein < 0.1 else z(klein, 1)} %. In den zwei anderen gemessenen Fällen liegt es vorn: wahr 0,5, geglaubt 0: "
            f"{m('0.5->0', 'neu_periode')} gegen {m('0.5->0', 'emsr_grenze')} %; wahr 1, geglaubt 0,5: {m('1->0.5', 'neu_periode')} gegen "
            f"{m('1->0.5', 'emsr_grenze')} %.")


# --- Verdikte ----------------------------------------------------------------------------------------------------------------------------------

def _verlust_text(x: float) -> str:
    """Eine Nachkommastelle; zwei, wenn ein von null verschiedener Verlust sonst als 0,0 erschiene."""
    return z(x, 2 if 0.005 <= x < 0.05 else 1)


def _schlechter_als_kein(kein: float, th: float, gr: float) -> str:
    t, g = th > kein + SCHWELLE, gr > kein + SCHWELLE
    if t and g:
        return f" Beide Lesarten verlieren damit mehr als gar kein Schutz ({_verlust_text(kein)} %)."
    if t:
        return f" In der Theft-Lesart ist das mehr als gar nicht zu schützen ({_verlust_text(kein)} %)."
    if g:
        return f" Als Buchungsgrenze ist das mehr als gar nicht zu schützen ({_verlust_text(kein)} %)."
    return ""


def verdict_lesart(kein: float, th: float, gr: float, y) -> tuple:
    """Experiment 1 und Kernfrage: dasselbe Niveaupaar in beiden Lesarten (Verluste in Prozent)."""
    if tuple(y) == (0, 0):
        return "info", f"EMSR-b schützt hier nichts (Niveaus {niveaus(y)}): beide Lesarten sind dasselbe wie gar kein Schutz ({_verlust_text(kein)} % Verlust)."
    zusatz = _schlechter_als_kein(kein, th, gr)
    if abs(th - gr) < SCHWELLE:
        return "info", (f"Hier ist die Lesart egal: Niveaus {niveaus(y)} verlieren in der Theft-Lesart {z(th, 2)} %, als Buchungsgrenze {z(gr, 2)} % "
                        f"(Unterschied unter {z(SCHWELLE)} Punkten).{zusatz}")
    if th > gr:
        return "warning", f"Dasselbe Niveaupaar ({niveaus(y)}) kostet in der Theft-Lesart {_verlust_text(th)} %, als Buchungsgrenze {_verlust_text(gr)} %.{zusatz}"
    return "info", f"Hier ist die Theft-Lesart besser: {_verlust_text(th)} gegen {_verlust_text(gr)} % als Buchungsgrenze, mit demselben Niveaupaar ({niveaus(y)}).{zusatz}"


def verdict_abstimmen(th: float, gr: float, paar_th, paar_gr) -> tuple:
    """Experiment 2: die je Lesart besten festen Niveaus (Verluste in Prozent)."""
    kopf = f"Bestes festes Paar, für diese Aufgabe gesucht: Theft {z(th, 2)} % (Niveaus {niveaus(paar_th)}), Buchungsgrenzen {z(gr, 2)} % (Niveaus {niveaus(paar_gr)})."
    if abs(th - gr) < SCHWELLE:
        urteil = f" Mit dem besten Paar sind beide gleich gut (Unterschied unter {z(SCHWELLE)} Punkten)."
        art = "info"
    else:
        urteil = f" Besser ist hier {'die Theft-Lesart' if th < gr else 'die Buchungsgrenze'}."
        art = "success"
    bestes = min(th, gr)
    if bestes >= SCHWELLE:
        rest = f" Das bessere feste Paar bleibt {z(bestes, 2)} % hinter der DP."
    else:
        rest = " Ein festes Niveaupaar kommt hier auf weniger als 0,1 % an die DP heran."
    return art, kopf + urteil + rest


def _rueckschritt(werte: dict, lesart: int):
    """Größtes Paar (selten, häufig), bei dem selteneres Neurechnen um mehr als die Schwelle weniger verliert; None, wenn es keines gibt."""
    folge = [1, 2, 4, 8, 0]
    bestes = None
    for i, selten in enumerate(folge):
        for haeufig in folge[i + 1:]:
            d = werte[haeufig][lesart] - werte[selten][lesart]
            if d > SCHWELLE and (bestes is None or d > bestes[0]):
                bestes = (d, selten, haeufig)
    return bestes


def verdict_neu(werte: dict) -> tuple:
    """Experiment 3: werte = {Zahl der Berechnungen: (Verlust Theft, Verlust Buchungsgrenzen)}."""
    alle = [v for paar in werte.values() for v in paar]
    if max(alle) - min(alle) < SCHWELLE:
        return "info", f"Neurechnen bringt hier nichts: alle Werte liegen bei {z(max(alle), 2)} % (Unterschied unter {z(SCHWELLE)} Punkten)."
    einmal_th, einmal_gr = werte[1]
    je = werte[0][0]
    text = (f"Je Periode neu gerechnet verliert die Regel {z(je, 2)} %, einmal gerechnet {z(einmal_th, 2)} % (Theft) "
            f"bzw. {z(einmal_gr, 2)} % (Buchungsgrenzen).")
    if je < min(einmal_th, einmal_gr) - SCHWELLE:
        art = "success"
    elif je > max(einmal_th, einmal_gr) + SCHWELLE:
        art = "warning"
    else:
        art = "info"
    kandidaten = [(r, name, i) for i, name in enumerate(("in der Theft-Lesart", "als Buchungsgrenzen")) if (r := _rueckschritt(werte, i))]
    if kandidaten:
        (_, selten, haeufig), name, i = max(kandidaten, key=lambda k: k[0][0])
        text += (f" Nicht jedes zusätzliche Neurechnen hilft: {name} verliert {NEU_NAMEN[selten]} gerechnet {z(werte[selten][i], 2)} %, "
                 f"{NEU_NAMEN[haeufig]} gerechnet {z(werte[haeufig][i], 2)} %.")
    return art, text


def prognose_text(fehler: int) -> str:
    if fehler == 0:
        return "richtig"
    return f"{abs(fehler)} % zu {'niedrig' if fehler < 0 else 'hoch'}"


def verdict_prognose(fehler: int, v: dict) -> tuple:
    """Experiment 4: v = Verluste je Regel (Schlüssel wie REGEL_NAMEN)."""
    if fehler == 0:
        return "info", ("Mit richtiger Prognose ist das die Lage aus den Experimenten 1 bis 3. "
                        f"Das Neurechnen verliert {z(v['neu'], 2)} %, die DP-Politik 0 %. Wählen Sie links einen Prognosefehler.")
    regeln = [k for k in REGEL_NAMEN if k != "dp_glaube"]
    bester = min(v[k] for k in regeln)
    vorn = [k for k in regeln if v[k] < bester + SCHWELLE]
    kopf = f"Prognose um {prognose_text(fehler)}. Unter den Regeln mit Schutzniveaus (auch 0 / 0) "
    if "neu" in vorn:
        andere = [VERDIKT_NAMEN[k] for k in vorn if k != "neu"]
        text = kopf + f"liegt das Neurechnen vorn ({z(v['neu'], 2)} %)"
        text += f", gleichauf mit: {', '.join(andere)}." if andere else "."
        art = "success"
    else:
        liste = [VERDIKT_NAMEN[k] for k in vorn]
        namen = " und ".join(filter(None, (", ".join(liste[:-1]), liste[-1])))
        verb = "liegen" if len(vorn) > 1 else "liegt"
        text = kopf + f"{verb} {namen} vorn ({z(bester, 2)} %), das Neurechnen bei {z(v['neu'], 2)} %."
        art = "warning"
    d = v["dp_glaube"]
    if d < v["neu"] - SCHWELLE:
        text += f" Die DP-Politik derselben Prognose ist besser als das Neurechnen ({z(d, 2)} %)."
    elif v["neu"] < d - SCHWELLE:
        text += f" Das Neurechnen ist hier besser als die DP-Politik derselben Prognose ({z(d, 2)} %)."
    else:
        text += f" Die DP-Politik derselben Prognose liegt gleichauf ({z(d, 2)} %)."
    return art, text


def verdict_raster(m: int, theft: int, grenze: int) -> tuple:
    """Experiment 5: m Aufgaben der Auswahl, davon theft/grenze mit den berechneten Niveaus schlechter als gar kein Schutz."""
    if m == 0:
        return "info", "Keine Aufgabe in dieser Auswahl."

    def zahl(k):
        return "in keiner" if k == 0 else f"in {k}"

    if theft == 0:
        text = f"In keiner der {m} Aufgaben dieser Auswahl ist die Theft-Lesart mit den EMSR-b-Niveaus schlechter als gar kein Schutz."
    else:
        text = f"In {theft} von {m} Aufgaben dieser Auswahl ist die Theft-Lesart mit den EMSR-b-Niveaus schlechter als gar kein Schutz."
    text += f" Dieselben Niveaus als Buchungsgrenzen: {zahl(grenze)}" + (" Aufgabe." if grenze == 0 else f" von {m} Aufgaben.")
    return ("warning" if theft or grenze else "success"), text
