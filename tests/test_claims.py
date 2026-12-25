"""Jede Zahl aus README und App wird hier nachgerechnet.

Die Tabellenzellen werden aus der README gelesen. Basisaufgabe und Varianten werden neu gerechnet (exakte Erwartungswerte); jede gedruckte Zelle muss die auf zwei
Stellen gerundete Zahl sein (Abstand höchstens eine halbe Einheit der zweiten Stelle, kein Spielraum darüber hinaus).
Die Zahlen des Rasters kommen aus aaz_tabellen.json (Erzeuger tools/aaz_make_tables.py, `--check` rechnet neu); eine Stichprobe der Zeilen wird hier nachgerechnet.
Die Datei hat vier Stellen: liegt ein gespeicherter Wert genau auf der Rundungsgrenze, entscheidet die Datei allein nicht (siehe `passt_fest`)."""

from pathlib import Path

import pytest

import aaz_emsr
import aaz_evaluation as E
import aaz_profil as P
import aaz_regeln as R
import aaz_welt as W
import aaz_werte as V

TOL = 0.006                      # nur für den Vergleich Rechnung gegen eingefrorene Datei
HALB = 0.005                     # halbe Einheit der zweiten Stelle
B = W.BASIS
README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def readme_tabelle(anfang):
    """Zellen der ersten Tabelle nach `anfang` (ohne Kopf und Trennzeile)."""
    zeilen = []
    for line in README.split(anfang, 1)[1].splitlines():
        if line.startswith("|"):
            zeilen.append([c.strip() for c in line.strip().strip("|").split("|")])
        elif zeilen:
            break
    return zeilen[2:]


def zahl(text):
    return float(text.replace("−", "-").replace(",", "."))


def paar(text):
    """„2,92 (2,80)“ -> ("2,92", "2,80")."""
    a, b = text.rstrip(")").split(" (")
    return a, b


def passt(wert, gedruckt, ort=""):
    """Ungerundete Rechnung gegen die gedruckte Zelle; 1e-9 Spielraum für das letzte Bit unter Linux."""
    assert abs(wert - zahl(gedruckt)) <= HALB + 1e-9, (ort, wert, gedruckt)


# Gespeicherte Werte genau auf der Rundungsgrenze: mit allen 600 Aufgaben ungerundet nachgerechnet (8,875039 bzw. 2,804993).
GRENZFAELLE = {("raster2", "1", "kein"): "8,88", ("raster2", "1", "abg_grenze"): "2,80"}


def passt_fest(gespeichert, gedruckt, ort=()):
    """Eingefrorener Wert (vier Stellen) gegen die gedruckte Zelle; auf der Grenze nur die nachgerechneten Fälle."""
    abstand = abs(gespeichert - zahl(gedruckt))
    if abstand >= HALB - 1e-9:
        assert abstand <= HALB + 1e-9 and GRENZFAELLE.get(ort) == gedruckt, (ort, gespeichert, gedruckt)


def verluste(a, mischung, reihenfolge=P.BILLIG_ZUERST, fehler=0):
    p = a.profil(mischung, reihenfolge)
    w = V.bewerte(a.preise, p, P.mit_prognosefehler(p, fehler), a.C)
    return w, V.verluste(w)


def pruefe(werte, soll):
    for name, s in soll.items():
        passt(werte[name], s, name)


SPALTEN = ("kein", "emsr_theft", "emsr_grenze", "abg_theft", "abg_grenze", "neu_theft")
NAMEN = ["gar kein Schutz", "EMSR-b fest, Theft", "EMSR-b fest, Buchungsgrenzen", "bestgewählt, Theft", "bestgewählt, Buchungsgrenzen", "EMSR-b je Periode neu"]


def test_basisaufgabe():
    assert (B.C, B.T, B.preise, B.nachfrage) == (20, 43, (1000.0, 600.0, 300.0), (6.0, 9.0, 15.0))


# Mischung: (kein, EMSR Theft, EMSR Grenzen, abg Theft, abg Grenzen, je Periode neu), Spalten der README-Tabelle
_T1 = readme_tabelle("### Basisaufgabe über die Mischung")
LAGEN = [(m, P.BILLIG_ZUERST) for m in (0.0, 0.1, 0.25, 0.5, 0.75, 1.0)] + [(0.0, P.TEUER_ZUERST)]
B1 = {lage: tuple(zeile[j + 1] for zeile in _T1) for j, lage in enumerate(LAGEN)}


@pytest.mark.parametrize("lage", list(B1))
def test_tabelle_ueber_die_mischung(lage):
    assert [zeile[0] for zeile in _T1] == NAMEN
    _, v = verluste(B, *lage)
    pruefe(v, dict(zip(SPALTEN, B1[lage])))
    assert v["neu_theft"] == pytest.approx(v["neu_grenze"], abs=1e-9)


def test_kernbotschaft_niveaus_und_erwarteter_erloes():
    w, v = verluste(B, 1.0)
    assert w.niveaus_emsr == (5, 16) and w.paar_theft == (0, 11) and w.paar_grenze == (0, 16)
    assert w.optimum == pytest.approx(12671.2, abs=0.1)
    assert round(v["emsr_theft"], 1) == 12.2 and round(v["emsr_grenze"], 1) == 5.7 and round(v["neu_theft"], 1) == 2.1
    assert round(v["abg_theft"], 1) == 4.5 and round(v["abg_grenze"], 1) == 5.4
    assert verluste(B, 0.0)[0].niveaus_emsr == (6, 16)


# R: (Theft, Grenzen)
_T4 = readme_tabelle("### Wie oft neu rechnen?")
_R4 = {"einmal": 1, "2": 2, "4": 4, "8": 8, "je Periode": 0}
B4 = {m: {_R4[zeile[0]]: (zeile[s], zeile[s + 1]) for zeile in _T4} for m, s in ((0.5, 1), (1.0, 3))}


@pytest.mark.parametrize("mischung", list(B4))
def test_wie_oft_neu_rechnen(mischung):
    p = B.profil(mischung)
    n = V.neurechnen(B.preise, p, p, B.C)
    assert sorted(B4[mischung]) == [0, 1, 2, 4, 8]
    for k, (th, gr) in B4[mischung].items():
        passt(n[k][0], th, k)
        passt(n[k][1], gr, k)
    if mischung == 1.0:
        assert n[8][1] > n[4][1] + 0.1                         # öfter ist nicht überall besser


# Varianten bei gleichmäßiger Mischung: (kein, EMSR Theft, EMSR Grenzen, abg Theft, abg Grenzen, je Periode neu)
B5 = {zeile[0]: tuple(zeile[1:]) for zeile in readme_tabelle("### Preise und Last")}


@pytest.mark.parametrize("name,aufgabe", W.VARIANTEN)
def test_varianten(name, aufgabe):
    assert (aufgabe.C, aufgabe.T) == (20, 43)
    _, v = verluste(aufgabe, 1.0)
    pruefe(v, dict(zip(SPALTEN, B5[name])))


def test_bei_wenig_last_verlieren_auch_die_buchungsgrenzen_mehr_als_kein_schutz():
    for aufgabe in (W.WENIG_LAST, W.TEURERE_UNTEN_WENIG_LAST):
        _, v = verluste(aufgabe, 1.0)
        assert v["emsr_grenze"] > v["kein"] and v["emsr_theft"] > v["kein"]


# Falsche Prognose, Basisaufgabe: (kein, EMSR Theft, EMSR Grenzen, abg Theft, abg Grenzen, DP-Politik, je Periode neu)
# Mischung 1 aus der README-Tabelle (ohne „kein“, das dort nicht steht); Mischung 0 steht im Fließtext.
_T8 = readme_tabelle("### Falsche Prognose")
_N8 = ["DP-Politik der Prognose", "EMSR-b je Periode neu", "bestgewählt, Theft", "bestgewählt, Buchungsgrenzen", "EMSR-b fest, Buchungsgrenzen", "EMSR-b fest, Theft"]
_K8 = ("dp_glaube", "neu_theft", "abg_theft", "abg_grenze", "emsr_grenze", "emsr_theft")
B8 = {(1.0, f): {"kein": "16,35", **{k: zeile[s] for k, zeile in zip(_K8, _T8)}} for f, s in ((-20, 1), (-10, 2), (10, 4), (20, 5))}
for _f, _werte in ((-20, ("38,23", "5,43", "5,43", "5,43", "5,43", "4,49", "5,43")), (20, ("38,23", "2,29", "2,29", "4,26", "4,26", "3,50", "2,29"))):
    B8[(0.0, _f)] = dict(zip(("kein", "emsr_theft", "emsr_grenze", "abg_theft", "abg_grenze", "dp_glaube", "neu_theft"), _werte))


@pytest.mark.parametrize("mischung,fehler", list(B8))
def test_basisaufgabe_mit_falscher_prognose(mischung, fehler):
    assert [zeile[0] for zeile in _T8] == _N8
    _, v = verluste(B, mischung, fehler=fehler)
    pruefe(v, B8[(mischung, fehler)])
    if mischung == 1.0 and fehler == 10:                      # Spalte „richtig“ derselben Tabelle
        _, richtig = verluste(B, 1.0)
        richtig["dp_glaube"] = 0.0
        pruefe(richtig, {k: zeile[3] for k, zeile in zip(_K8, _T8)})
    for teil in ("(4,26) schlechter als die EMSR-b-Niveaus (2,29)", "alle Regeln mit Schutz 5,43 % (DP-Politik der Prognose: 4,49 %)"):
        assert teil in README, teil


def test_emsr_mit_poisson_streuung_gibt_die_niveaus_der_schutzniveau_demo():
    """Grenzen-Tabelle der App: hier 6 / 16 bei billig zuerst, mit Poisson-Nachfrage derselben Mittel 5 / 16."""
    assert R.niveaus_emsr(B.preise, B.profil(0.0), B.C) == (6, 16)
    assert aaz_emsr.emsr_b(B.preise, [(m, m) for m in B.nachfrage], B.C) == [5, 16]


# --- Raster (aaz_tabellen.json) ----------------------------------------------------------------------------------------------------------------

TAB = E.lade_tabellen()
R1, R2 = TAB["raster1"], TAB["raster2"]
REGELN = ("kein", "emsr_theft", "emsr_grenze", "abg_theft", "abg_grenze", "neu_periode")
STUFEN = ("0", "0.25", "0.5", "1", "teuer")          # Spalten der Raster-Tabelle in der README


@pytest.mark.parametrize("raster", ["raster1", "raster2"])
def test_raster_mediane(raster):
    assert TAB[raster]["n"] == 600 and TAB[raster]["seed"] == {"raster1": 8001, "raster2": 8002}[raster]
    zeilen = readme_tabelle("### 600 Zufallsaufgaben")
    assert len(zeilen) == len(REGELN)
    nr = {"raster1": 0, "raster2": 1}[raster]
    for r, zeile in zip(REGELN, zeilen):
        for j, stufe in enumerate(STUFEN):
            passt_fest(TAB[raster]["stufen"][stufe][r]["median"], paar(zeile[j + 1])[nr], (raster, stufe, r))


def test_raster_weitere_kennzahlen_bei_gleichmaessiger_mischung():
    e = R1["stufen"]["1"]
    p95, ueber = readme_tabelle("Bei Mischung 1 (Zufalls-Seed 8001):")
    for j, r in enumerate(REGELN):
        passt_fest(e[r]["p95"], p95[j + 1], ("p95", r))
    assert [e[r]["ueber1"] for r in REGELN] == [int(c) for c in ueber[1:]] == [526, 595, 570, 502, 511, 253]
    assert "4,78 / 2,09 / 1,12 % (Theft) und 2,35 / 1,60 / 1,24 % (Buchungsgrenzen)" in README
    for r, gedruckt in zip(("neu2_theft", "neu4_theft", "neu8_theft", "neu2_grenze", "neu4_grenze", "neu8_grenze"),
                           ("4,78", "2,09", "1,12", "2,35", "1,60", "1,24")):
        passt_fest(e[r]["median"], gedruckt, ("neu", r))


def _z(raster, stufe):
    return TAB[raster]["stufen"][stufe]["zaehlungen"]


def test_raster_zaehlungen_und_vorab_festgelegte_kriterien():
    z1 = _z("raster1", "1")
    assert (z1["theft_schlechter_als_kein"], z1["grenze_schlechter_als_kein"]) == (335, 164)
    assert (_z("raster2", "1")["theft_schlechter_als_kein"], _z("raster2", "1")["grenze_schlechter_als_kein"]) == (333, 151)
    assert (z1["abg_theft_besser"], z1["abg_grenze_besser"], _z("raster2", "1")["abg_theft_besser"], _z("raster2", "1")["abg_grenze_besser"]) == (424, 0, 419, 0)
    assert (z1["theft_minus_grenze_ueber_schwelle"], z1["grenze_minus_theft_ueber_schwelle"]) == (581, 0)
    assert (z1["seltener_besser_theft"], z1["seltener_besser_grenze"], z1["neu_vor_bestem_abg"], z1["abg_vor_neu"]) == (13, 27, 584, 0)
    assert (_z("raster1", "0.25")["abg_grenze_besser"], _z("raster1", "0.25")["abg_theft_besser"]) == (69, 346)
    for lesart in ("theft", "grenze"):
        assert (_z("raster1", "0")[f"abg_{lesart}_abweichend_von_emsr"], _z("raster2", "0")[f"abg_{lesart}_abweichend_von_emsr"]) == (42, 37)
    assert "die bestgewählten Paare beider Lesarten tun es in je 42 (37) Aufgaben" in README
    z2 = _z("raster2", "1")
    assert (z2["theft_minus_grenze_ueber_schwelle"], z2["grenze_minus_theft_ueber_schwelle"]) == (575, 2)
    assert (z2["seltener_besser_theft"], z2["seltener_besser_grenze"], z2["neu_vor_bestem_abg"], z2["abg_vor_neu"]) == (19, 24, 578, 0)
    assert (_z("raster2", "0.25")["abg_grenze_besser"], _z("raster2", "0.25")["abg_theft_besser"]) == (68, 350)
    for raster in ("raster1", "raster2"):
        s = TAB[raster]["stufen"]
        assert TAB[raster]["max_abweichung_lesarten_je_periode"] < 1e-9                      # (c) je Periode neu: beide Lesarten gleich
        assert s["1"]["emsr_theft"]["median"] > s["1"]["kein"]["median"]                     # (a)
        assert s["1"]["abg_theft"]["median"] < s["1"]["abg_grenze"]["median"]                # (b) die Lesart ist kein Rang
        assert s["1"]["emsr_theft"]["median"] - s["1"]["emsr_grenze"]["median"] > 1.0        # (j) Kernbotschaft
        assert _z(raster, "0")["emsr_lesarten_ungleich"] == 0                                # (f) billig zuerst: feste EMSR-b-Lesarten gleich
        assert _z(raster, "0")["neu_abweichend_von_emsr"] == 0
        assert _z(raster, "teuer")["kein_optimal"] == TAB[raster]["n"]                       # (g)


def _fehler(raster, stufe, e):
    return TAB[raster]["fehler"][stufe][str(e)]


def test_raster_falsche_prognose_gegenprobe_weicht_wenig_ab():
    for e in (-20, -10, 10, 20):
        for r in ("emsr_theft", "emsr_grenze", "abg_theft", "abg_grenze", "neu_periode", "dp_glaube"):
            assert abs(_fehler("raster1", "1", e)[r]["median"] - _fehler("raster2", "1", e)[r]["median"]) <= 0.245, (e, r)


def test_raster_falsche_prognose():
    zeilen = readme_tabelle("600 Zufallsaufgaben, Mischung 1, Mediane")
    regeln = ("dp_glaube", "neu_periode", "abg_theft", "abg_grenze", "emsr_grenze", "emsr_theft")
    assert [zeile[0] for zeile in zeilen] == _N8
    for r, zeile in zip(regeln, zeilen):
        for j, e in enumerate((-20, -10, 10, 20)):
            passt_fest(_fehler("raster1", "1", e)[r]["median"], zeile[j + 1], ("prognose", e, r))
    for raster in ("raster1", "raster2"):
        assert E.kleinster_vorsprung(TAB, raster) >= 0.2                                     # (d) Neurechnen vor jeder festen Regel, Mischung 1
        for e in (-20, -10, 10, 20):                                                         # (d) Gegenfall billig zuerst
            assert _fehler(raster, "0", e)["emsr_grenze"]["median_minus_neu"] == pytest.approx(0.0, abs=0.05)
        for stufe in ("0.25", "0.5"):
            assert _fehler(raster, stufe, -20)["emsr_theft"]["median_minus_neu"] < 0
    assert 1.3 <= min(E.kleinster_vorsprung(TAB, "raster1"), E.kleinster_vorsprung(TAB, "raster2")) < 1.4      # im Text abgerundet: „mindestens 1,3“
    assert (_fehler("raster1", "0.5", -20)["emsr_theft"]["neu_schlechter"], _fehler("raster1", "0.25", -20)["emsr_theft"]["neu_schlechter"],
            _fehler("raster1", "0.25", -10)["emsr_theft"]["neu_schlechter"]) == (324, 424, 214)
    assert (_fehler("raster1", "1", -20)["dp_glaube"]["besser_als_neu"], _fehler("raster1", "1", 20)["dp_glaube"]["schlechter_als_neu"]) == (517, 380)
    assert (_fehler("raster2", "1", -20)["dp_glaube"]["besser_als_neu"], _fehler("raster2", "1", 20)["dp_glaube"]["schlechter_als_neu"]) == (523, 354)


KURVE_FAELLE = ("0->0.5", "0.5->0", "0.5->1", "1->0.5")          # Zeilen der README-Tabelle
KURVE_REGELN = ("dp_glaube", "emsr_theft", "emsr_grenze", "abg_theft", "abg_grenze", "neu_periode")


def test_raster_falsche_buchungskurve():
    zeilen = readme_tabelle("### Falsche Buchungskurve")
    assert [zeile[0].replace(" → ", "->").replace(",", ".") for zeile in zeilen] == list(KURVE_FAELLE)
    for fall, zeile in zip(KURVE_FAELLE, zeilen):
        for j, r in enumerate(KURVE_REGELN):
            a, b = paar(zeile[j + 1])
            passt_fest(R1["kurve"][fall][r]["median"], a, ("kurve1", fall, r))
            passt_fest(R2["kurve"][fall][r]["median"], b, ("kurve2", fall, r))
    for raster in (R1, R2):
        for fall in ("0->0.5", "0.5->1"):          # Neurechnen hinter den festen Buchungsgrenzen
            assert raster["kurve"][fall]["neu_periode"]["median"] > raster["kurve"][fall]["emsr_grenze"]["median"]
        for fall in ("0.5->0", "1->0.5"):
            assert raster["kurve"][fall]["neu_periode"]["median"] < raster["kurve"][fall]["emsr_grenze"]["median"]


GROESSE = {int(zeile[0]): (int(zeile[1]), *zeile[2:]) for zeile in readme_tabelle("### Größe der Abfahrt")}


def test_groesse():
    assert sorted(GROESSE) == [5, 10, 20, 40, 80]
    for c, (perioden, *soll) in GROESSE.items():
        e = TAB["groesse"][str(c)]
        assert e["T"] == perioden
        for r, spalte, gedruckt in zip(REGELN, SPALTEN, soll):
            if abs(e[r] - zahl(gedruckt)) < HALB - 1e-9:
                continue
            _, v = verluste(W.familie(c, 1.5, 600, 300), 1.0)      # gespeicherter Wert auf der Rundungsgrenze: ungerundet rechnen
            assert v[spalte] == pytest.approx(e[r], abs=TOL)
            passt(v[spalte], gedruckt, (c, r))


@pytest.mark.parametrize("c", [5, 10, 20])
def test_groesse_nachgerechnet(c):
    a = W.familie(c, 1.5, 600, 300)
    _, v = verluste(a, 1.0)
    perioden, *soll = GROESSE[c]
    assert a.T == perioden
    pruefe(v, dict(zip(SPALTEN, soll)))


@pytest.mark.parametrize("i", [0, 137, 599])
def test_stichprobe_der_rasterzeilen_nachgerechnet(i):
    a = W.zufallsaufgaben(R1["seed"], R1["n"])[i]
    assert R1["aufgaben"][i] == pytest.approx([a.C, a.preise[1], a.preise[2], a.last, a.T], abs=1e-3)
    for stufe, mischung, reihenfolge in (("0.5", 0.5, P.BILLIG_ZUERST), ("1", 1.0, P.BILLIG_ZUERST), ("teuer", 0.0, P.TEUER_ZUERST)):
        w, v = verluste(a, mischung, reihenfolge)
        n = V.neurechnen(a.preise, a.profil(mischung, reihenfolge), a.profil(mischung, reihenfolge), a.C, stufen=(4,))
        zeile = dict(zip(R1["spalten"], R1["zeilen"][stufe][i]))
        for spalte, schluessel in zip(REGELN, ("kein", "emsr_theft", "emsr_grenze", "abg_theft", "abg_grenze", "neu_theft")):
            assert zeile[spalte] == pytest.approx(v[schluessel], abs=TOL), (stufe, spalte)
        assert (zeile["neu4_theft"], zeile["neu4_grenze"]) == pytest.approx(n[4], abs=TOL)


# --- Sätze, die die App aus dem Raster baut -----------------------------------------------------------------------------------------------------

def test_saetze_der_app():
    s = E.satz_raster_lesart(TAB)
    for teil in ("11,2 % in der Theft-Lesart", "3,6 % als Buchungsgrenzen", "gar kein Schutz 8,9 bis 9,3 %", "In 335 der 600 Aufgaben", "in 164.",
                 "in jeder der 600 Aufgaben", "in 600 von 600"):
        assert teil in s, teil
    s = E.satz_raster_abstimmen(TAB)
    for teil in ("2,5 gegen 2,9 %", "in 424 Aufgaben, die Buchungsgrenze in keiner", "in 69 Aufgaben besser, die Theft-Lesart in 346"):
        assert teil in s, teil
    s = E.satz_raster_neu(TAB)
    assert "bei 0,8 %" in s and "in 13 Aufgaben (Theft) bzw. 27 Aufgaben" in s
    s = E.satz_raster_prognose(TAB)
    for teil in ("mindestens 1,3 Punkte", "in 324 und bei Mischung 0,25 in 424", "bei 0,0 Punkten", "in 517 Aufgaben besser", "in 380 Aufgaben schlechter"):
        assert teil in s, teil
    s = E.satz_kurve(TAB)
    assert "|" not in s
    for teil in ("3,2 bis 3,9 %, die festen Buchungsgrenzen 2,7 %", "3,0 bis 3,4 %, die festen Niveaus unter 0,1 %", "1,5 gegen 2,9 %", "0,8 gegen 3,6 %"):
        assert teil in s, teil


def test_raster_auswahl_ohne_filter_zaehlt_wie_die_tabelle():
    for stufe in R1["stufen"]:
        m, theft, grenze = E.raster_zaehlungen(E.raster_auswahl(TAB, stufe))
        z_ = _z("raster1", stufe)
        assert m == 600 and abs(theft - z_["theft_schlechter_als_kein"]) == 0 and abs(grenze - z_["grenze_schlechter_als_kein"]) == 0, (stufe, theft, grenze)


def test_band_regel():
    assert E.band(9.29, 8.88) == "8,9 bis 9,3" and E.band(11.18, 10.92) == "11,2"


def test_billig_zuerst_der_restverlust_kommt_aus_geteilten_perioden():
    a = B
    p = a.profil(0.0)
    assert [t for t in range(a.T) if (p[t] > 1e-12).sum() > 1] == [21, 34]          # zwei Perioden, in denen zwei Klassen anfragen können
    assert round(V.bewerte(a.preise, p, p, a.C).verlust(V.bewerte(a.preise, p, p, a.C).emsr_theft), 2) == 0.04
    for T in (50, 60):                                                               # beide Blockgrenzen auf Periodengrenzen
        q = W.Aufgabe(a.preise, a.nachfrage, a.C, T).profil(0.0)
        assert all((q[t] > 1e-12).sum() <= 1 for t in range(T))
        w = V.bewerte(a.preise, q, q, a.C)
        for wert in (w.emsr_theft, w.emsr_grenze, w.abg_theft, w.abg_grenze, w.neu_theft, w.neu_grenze):
            assert abs(w.verlust(wert)) < 0.005, (T, w.verlust(wert))
