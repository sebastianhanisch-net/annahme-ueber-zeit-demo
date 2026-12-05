"""Erzeugt die eingefrorenen Raster der Demo (aaz_tabellen.json). Mit --check wird neu gerechnet und gegen die Datei verglichen.

Aufruf:  python tools/aaz_make_tables.py [--check] [--nur TEIL]
Teile: raster1 (Zufallsaufgaben, Seed 8001), raster2 (Gegenprobe, Seed 8002), groesse (Basisfamilie bei C = 5 bis 80).

VOR DEM ERSTEN LAUF FESTGELEGT („abgestimmt“ heißt in App und README „bestgewählt“):
  (a) Bei gleichmäßiger Mischung wird „die Theft-Lesart fester EMSR-b-Niveaus ist im Median schlechter als gar kein Schutz“ nur geschrieben, wenn der
      Median es im Raster 8001 zeigt; dazu immer die Zahl der Aufgaben, in denen es so ist.
  (b) „Abgestimmt“ heißt Vollsuche über alle verschachtelten Paare je Lesart. Liegt die abgestimmte Theft-Lesart bei gleichmäßiger Mischung im Median
      unter den abgestimmten Buchungsgrenzen, heißt das: Die Lesart ist kein Rang, nur für gerechnete, nicht abgestimmte Niveaus ist Theft schlecht.
      Dazu die Zählung: Theft um mehr als 0,1 Punkte besser / Grenzen um mehr als 0,1 Punkte besser / Rest.
  (c) Je Periode neu gerechnet müssen beide Lesarten denselben Wert geben (Prüfung über alle Aufgaben).
  (d) Prognose aller Ankunftswahrscheinlichkeiten um +-10 / +-20 % falsch, alle Regeln mit derselben falschen Prognose:
      Bleibt der Vorsprung des Neurechnens gegen die festen Buchungsgrenzen (EMSR-b) im Median unter 0,2 Punkten, wird geschrieben, dass Neurechnen
      dann gegen die falsche Prognose nicht hilft. „Neurechnen liegt im Median vor jeder festen Regel“ nur, wenn der Median von (feste Regel minus
      Neurechnen) für jede der vier festen Regeln mindestens 0,2 Punkte ist.
  (e) „Auch Buchungsgrenzen können mehr verlieren als gar kein Schutz“ wird mit der Zählung geschrieben (jede Zahl ab 1).
  (f) „Billig zuerst sind die Schutzregeln gleich“ nur für feste EMSR-b-Niveaus in beiden Lesarten (dort rechnerisch gleich); für abgestimmt und neu
      gerechnet wird die Zahl der Aufgaben genannt, in denen sie um mehr als 0,1 Punkte vom festen EMSR-b abweichen.
  (g) Teuer zuerst: gar kein Schutz ist in diesem Modell optimal (Prüfung: Verlust 0 in jeder Aufgabe).
  (h) „Öfter rechnen ist nicht immer besser“: Zahl der Aufgaben, in denen irgendein selteneres Neurechnen (1, 2, 4, 8) um mehr als 0,1 Punkte
      weniger verliert als ein häufigeres, je Lesart.
  (i) Stabilität: Ein Median aus Raster 8001 steht nur dann als Zahl im Text, wenn Raster 8002 um höchstens 0,3 Punkte abweicht, ein Anteil nur bei
      höchstens 5 Prozentpunkten Abweichung; sonst ein Band.
  (j) Die Kernbotschaft „dasselbe Niveaupaar, andere Lesart, anderer Verlust“ setzt voraus, dass bei gleichmäßiger Mischung der Median der festen
      Theft-Lesart mehr als 1 Punkt über dem der festen Buchungsgrenzen liegt.
  (k) Falsche Buchungskurve bei richtigen Summen (geglaubte Mischung ungleich wahrer): nur Mediane berichten, keine Verallgemeinerung.

Zähleinheit überall: Verlust des erwarteten Erlöses je Abfahrt in Prozent der zeitabhängigen DP desselben Ankunftsprozesses (richtige Prognose)."""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import aaz_dp as DP  # noqa: E402
import aaz_profil as P  # noqa: E402
import aaz_regeln as R  # noqa: E402
import aaz_welt as W  # noqa: E402
import aaz_werte as V  # noqa: E402

DATEI = ROOT / "aaz_tabellen.json"
T0 = time.time()

N_RASTER = 600
SEEDS = {"raster1": 8001, "raster2": 8002}
STUFEN = (("0", 0.0, P.BILLIG_ZUERST), ("0.25", 0.25, P.BILLIG_ZUERST), ("0.5", 0.5, P.BILLIG_ZUERST), ("1", 1.0, P.BILLIG_ZUERST),
          ("teuer", 0.0, P.TEUER_ZUERST))
SPALTEN = ("kein", "emsr_theft", "emsr_grenze", "abg_theft", "abg_grenze", "neu2_theft", "neu2_grenze", "neu4_theft", "neu4_grenze",
           "neu8_theft", "neu8_grenze", "neu_periode")
FEHLER = (-20, -10, 10, 20)
FEHLER_REGELN = ("dp_glaube", "emsr_theft", "emsr_grenze", "abg_theft", "abg_grenze", "neu_periode")
KURVE_FALSCH = (("0", "0.5"), ("0.5", "0"), ("0.5", "1"), ("1", "0.5"))   # (wahre Mischung, geglaubte Mischung), billig zuerst
GROESSEN = (5, 10, 20, 40, 80)
SCHWELLE = 0.1


def melde(text):
    print(f"[{time.time() - T0:6.0f} s] {text}", flush=True)


def runde(x, k=4):
    return round(float(x), k) + 0.0


def zeile_wahr(a, profil) -> tuple:
    """Verluste aller Regeln mit richtiger Prognose in der Reihenfolge SPALTEN; dazu die Abweichung der beiden Lesarten bei Neurechnen je Periode."""
    w = V.bewerte(a.preise, profil, profil, a.C)
    n = V.neurechnen(a.preise, profil, profil, a.C, stufen=(2, 4, 8))
    werte = [w.verlust(w.kein), w.verlust(w.emsr_theft), w.verlust(w.emsr_grenze), w.verlust(w.abg_theft), w.verlust(w.abg_grenze),
             n[2][0], n[2][1], n[4][0], n[4][1], n[8][0], n[8][1], w.verlust(w.neu_theft)]
    abweichung = abs(w.neu_theft - w.neu_grenze) / max(w.optimum, 1.0)
    return werte, abweichung, w


def zeile_glaube(a, profil, glaube, optimum) -> list:
    """Verluste in der Reihenfolge FEHLER_REGELN, wenn alle Regeln aus `glaube` rechnen."""
    dp = DP.loese(a.preise, glaube, a.C)
    y = R.niveaus_emsr(a.preise, glaube, a.C)
    ab = V.abstimmen(a.preise, glaube, a.C)
    werte = (DP.wert_der_politik(a.preise, profil, dp.werte, a.C), R.wert_theft(a.preise, profil, a.C, y), R.wert_grenze(a.preise, profil, a.C, y),
             R.wert_theft(a.preise, profil, a.C, ab.paar_theft), R.wert_grenze(a.preise, profil, a.C, ab.paar_grenze),
             R.neu_theft(a.preise, profil, glaube, a.C, 0))
    return [DP.verlust_prozent(optimum, v) for v in werte]


def zusammenfassung(spalte) -> dict:
    a = np.asarray(spalte, dtype=float)
    return {"median": runde(np.median(a)), "p95": runde(np.quantile(a, 0.95)), "max": runde(a.max()),
            "ueber1": int((a > 1.0).sum())}


def raster(seed: int, n: int, mit_zeilen: bool) -> dict:
    aufgaben = W.zufallsaufgaben(seed, n)
    stufen = {name: [] for name, _, _ in STUFEN}
    fehler = {name: {e: [] for e in FEHLER} for name, _, _ in STUFEN}
    kurve = {k: [] for k in KURVE_FALSCH}
    max_abweichung = 0.0
    for i, a in enumerate(aufgaben):
        profile = {name: a.profil(m, o) for name, m, o in STUFEN}
        for name, _, _ in STUFEN:
            p = profile[name]
            werte, abw, w = zeile_wahr(a, p)
            max_abweichung = max(max_abweichung, abw)
            stufen[name].append(werte)
            for e in FEHLER:
                fehler[name][e].append(zeile_glaube(a, p, P.mit_prognosefehler(p, e), w.optimum))
            for wahr, geglaubt in KURVE_FALSCH:
                if wahr == name:
                    kurve[(wahr, geglaubt)].append(zeile_glaube(a, p, a.profil(float(geglaubt)), w.optimum))
        if (i + 1) % 100 == 0:
            melde(f"Raster {seed}: {i + 1}/{n}")

    out = {"seed": seed, "n": n, "max_abweichung_lesarten_je_periode": float(f"{max_abweichung:.2e}"), "stufen": {}, "fehler": {}, "kurve": {}}
    for name, _, _ in STUFEN:
        m = np.array(stufen[name])
        s = {k: m[:, j] for j, k in enumerate(SPALTEN)}
        eintrag = {k: zusammenfassung(s[k]) for k in SPALTEN}
        best_abg = np.minimum(s["abg_theft"], s["abg_grenze"])
        reihen_theft = np.stack([s["emsr_theft"], s["neu2_theft"], s["neu4_theft"], s["neu8_theft"]])
        reihen_grenze = np.stack([s["emsr_grenze"], s["neu2_grenze"], s["neu4_grenze"], s["neu8_grenze"]])

        def seltener_besser(reihen):
            zahl = 0
            for k in range(reihen.shape[1]):
                v = reihen[:, k]
                zahl += any(v[i] < v[j] - SCHWELLE for i in range(len(v)) for j in range(i + 1, len(v)))
            return int(zahl)

        eintrag["zaehlungen"] = {
            "theft_schlechter_als_kein": int((s["emsr_theft"] > s["kein"] + 1e-9).sum()),
            "grenze_schlechter_als_kein": int((s["emsr_grenze"] > s["kein"] + 1e-9).sum()),
            "theft_minus_grenze_ueber_schwelle": int((s["emsr_theft"] > s["emsr_grenze"] + SCHWELLE).sum()),
            "grenze_minus_theft_ueber_schwelle": int((s["emsr_grenze"] > s["emsr_theft"] + SCHWELLE).sum()),
            "abg_theft_besser": int((s["abg_theft"] < s["abg_grenze"] - SCHWELLE).sum()),
            "abg_grenze_besser": int((s["abg_grenze"] < s["abg_theft"] - SCHWELLE).sum()),
            "neu_vor_bestem_abg": int((s["neu_periode"] < best_abg - SCHWELLE).sum()),
            "abg_vor_neu": int((best_abg < s["neu_periode"] - SCHWELLE).sum()),
            "kein_optimal": int((s["kein"] <= 1e-6).sum()),
            "abg_theft_abweichend_von_emsr": int((np.abs(s["abg_theft"] - s["emsr_theft"]) > SCHWELLE).sum()),
            "abg_grenze_abweichend_von_emsr": int((np.abs(s["abg_grenze"] - s["emsr_grenze"]) > SCHWELLE).sum()),
            "neu_abweichend_von_emsr": int((np.abs(s["neu_periode"] - s["emsr_theft"]) > SCHWELLE).sum()),
            "emsr_lesarten_ungleich": int((np.abs(s["emsr_theft"] - s["emsr_grenze"]) > 1e-6).sum()),
            "seltener_besser_theft": seltener_besser(reihen_theft),
            "seltener_besser_grenze": seltener_besser(reihen_grenze),
            "median_grenze_minus_theft_abg": runde(np.median(s["abg_grenze"] - s["abg_theft"])),
        }
        out["stufen"][name] = eintrag
        out["fehler"][name] = {}
        for e in FEHLER:
            f = np.array(fehler[name][e])
            spalten = {k: f[:, j] for j, k in enumerate(FEHLER_REGELN)}
            eintrag_f = {k: zusammenfassung(v) for k, v in spalten.items()}
            for k in ("emsr_theft", "emsr_grenze", "abg_theft", "abg_grenze"):
                d = spalten[k] - spalten["neu_periode"]
                eintrag_f[k]["median_minus_neu"] = runde(np.median(d))
                eintrag_f[k]["neu_schlechter"] = int((d < -SCHWELLE).sum())
            eintrag_f["dp_glaube"]["besser_als_neu"] = int((spalten["dp_glaube"] < spalten["neu_periode"] - SCHWELLE).sum())
            eintrag_f["dp_glaube"]["schlechter_als_neu"] = int((spalten["neu_periode"] < spalten["dp_glaube"] - SCHWELLE).sum())
            out["fehler"][name][str(e)] = eintrag_f
    for (wahr, geglaubt), zeilen in kurve.items():
        f = np.array(zeilen)
        out["kurve"][f"{wahr}->{geglaubt}"] = {k: zusammenfassung(f[:, j]) for j, k in enumerate(FEHLER_REGELN)}
    if mit_zeilen:
        out["spalten"] = list(SPALTEN)
        out["aufgaben"] = [[a.C, runde(a.preise[1], 3), runde(a.preise[2], 3), runde(a.last, 6), a.T] for a in aufgaben]
        out["zeilen"] = {name: [[runde(x) for x in z] for z in stufen[name]] for name, _, _ in STUFEN}
    return out


def groesse() -> dict:
    """Basisfamilie (Nachfrage je Platz 1,5, Preise 1000/600/300), gleichmäßige Mischung, wachsende Kapazität."""
    out = {}
    for C in GROESSEN:
        a = W.familie(C, 1.5, 600, 300)
        p = a.profil(1.0)
        opt = DP.loese(a.preise, p, C).wert
        y = R.niveaus_emsr(a.preise, p, C)
        ab = V.abstimmen(a.preise, p, C)
        werte = {"kein": R.wert_theft(a.preise, p, C, (0, 0)), "emsr_theft": R.wert_theft(a.preise, p, C, y),
                 "emsr_grenze": R.wert_grenze(a.preise, p, C, y), "abg_theft": R.wert_theft(a.preise, p, C, ab.paar_theft),
                 "abg_grenze": R.wert_grenze(a.preise, p, C, ab.paar_grenze), "neu_periode": R.neu_theft(a.preise, p, p, C, 0)}
        out[str(C)] = {"T": a.T, **{k: runde(DP.verlust_prozent(opt, v)) for k, v in werte.items()}}
        melde(f"Größe C = {C}")
    return out


def baue(nur=None) -> dict:
    teile = {"raster1": lambda: raster(SEEDS["raster1"], N_RASTER, True), "raster2": lambda: raster(SEEDS["raster2"], N_RASTER, False),
             "groesse": groesse}
    gewaehlt = [nur] if nur else list(teile)
    out = {}
    for name in gewaehlt:
        melde(f"Teil {name}")
        out[name] = teile[name]()
    return out


def vergleiche(alt, neu, pfad="", abs_tol=0.02, rel_tol=0.01) -> list:
    """Abweichungen zwischen gespeichertem und neu gerechnetem Stand (Zählungen mit Spielraum 2, Zahlen mit Toleranz: Linux-Rundung)."""
    fehler = []
    if isinstance(neu, dict):
        for k, v in neu.items():
            fehler += vergleiche(alt.get(k) if isinstance(alt, dict) else None, v, f"{pfad}/{k}", abs_tol, rel_tol)
    elif isinstance(neu, list):
        if not isinstance(alt, list) or len(alt) != len(neu):
            return [f"{pfad}: Länge verschieden"]
        for i, (a, b) in enumerate(zip(alt, neu)):
            fehler += vergleiche(a, b, f"{pfad}[{i}]", abs_tol, rel_tol)
    elif pfad.endswith("max_abweichung_lesarten_je_periode"):
        if not (neu < 1e-9 and alt is not None and alt < 1e-9):
            fehler.append(f"{pfad}: {alt} gegen {neu}")
    elif isinstance(neu, float):
        if alt is None or abs(alt - neu) > max(abs_tol, rel_tol * abs(neu)):
            fehler.append(f"{pfad}: {alt} gegen {neu}")
    elif isinstance(neu, int):
        if alt is None or abs(alt - neu) > 2:
            fehler.append(f"{pfad}: {alt} gegen {neu}")
    elif alt != neu:
        fehler.append(f"{pfad}: {alt} gegen {neu}")
    return fehler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--nur", choices=("raster1", "raster2", "groesse"))
    args = ap.parse_args()
    neu = baue(args.nur)
    neu = json.loads(json.dumps(neu))
    if args.check:
        alt = json.loads(DATEI.read_text(encoding="utf-8"))
        fehler = []
        for name, teil in neu.items():
            fehler += vergleiche(alt.get(name), teil, name)
        for f in fehler[:20]:
            print(f)
        melde(f"{len(fehler)} Abweichungen")
        sys.exit(1 if fehler else 0)
    alt = json.loads(DATEI.read_text(encoding="utf-8")) if DATEI.exists() else {}
    alt.update(neu)
    with open(DATEI, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(alt, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    melde(f"geschrieben: {DATEI.name} ({DATEI.stat().st_size} Bytes)")


if __name__ == "__main__":
    main()
