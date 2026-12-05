"""Ankunftsprofil: Wahrscheinlichkeit je Periode, dass eine Anfrage der Klasse j kommt.

Index 0 ist die teuerste Klasse. `profil[t, j]` ist die Wahrscheinlichkeit, dass in Periode t eine Anfrage der Klasse j kommt; je Periode höchstens eine
Anfrage (Zeilensumme höchstens 1), unabhängig über die Perioden. Die erwartete Nachfrage je Klasse (Spaltensumme) hängt nicht von der Mischung ab.

Nur numpy und Standardbibliothek."""

import math

import numpy as np

BILLIG_ZUERST = "billig zuerst"
TEUER_ZUERST = "teuer zuerst"
REIHENFOLGEN = (BILLIG_ZUERST, TEUER_ZUERST)
MAX_JE_PERIODE = 0.7          # Zahl der Perioden wird so gewählt, dass die Zeilensumme höchstens so groß ist
MIN_LAST_FUER_PERIODEN = 1.5  # unterhalb dieser Last bleibt die Zahl der Perioden fest (dann gibt es Perioden ohne Anfrage)


def perioden(nachfrage_summe: float, C: int) -> int:
    """Zahl der Perioden: ceil(max(erwartete Nachfrage, 1,5 · C) / 0,7), mindestens 1. Bei C = 20 und bis zu 30 erwarteten Anfragen sind es 43."""
    return max(1, math.ceil(round(max(nachfrage_summe, MIN_LAST_FUER_PERIODEN * C) / MAX_JE_PERIODE, 9)))


def bloecke(nachfrage, T: int, reihenfolge: str = BILLIG_ZUERST) -> np.ndarray:
    """Jede Klasse bucht in einem eigenen Block, dessen Länge proportional zu ihrer erwarteten Nachfrage ist.

    `billig zuerst`: die billigste Klasse (höchster Index) zuerst; `teuer zuerst`: Index 0 zuerst. Eine Blockgrenze mitten in einer Periode teilt
    diese Periode anteilig."""
    if reihenfolge not in REIHENFOLGEN:
        raise ValueError(f"unbekannte Reihenfolge {reihenfolge!r}")
    d = [float(x) for x in nachfrage]
    n = len(d)
    summe = sum(d)
    p = np.zeros((T, n))
    if summe <= 0:
        return p
    folge = range(n) if reihenfolge == TEUER_ZUERST else range(n - 1, -1, -1)
    start = 0.0
    for j in folge:
        ende = start + T * d[j] / summe
        if d[j] > 0:
            for t in range(T):
                ueberlappung = max(0.0, min(t + 1, ende) - max(t, start))
                p[t, j] = ueberlappung * d[j] / (ende - start)
        start = ende
    return p


def profil(nachfrage, T: int, mischung: float = 1.0, reihenfolge: str = BILLIG_ZUERST) -> np.ndarray:
    """Mischung 0: Blöcke in der gewählten Reihenfolge; Mischung 1: je Klasse in allen Perioden dieselbe Wahrscheinlichkeit; dazwischen linear gemischt."""
    if not 0.0 <= mischung <= 1.0:
        raise ValueError("die Mischung liegt zwischen 0 und 1")
    block = bloecke(nachfrage, T, reihenfolge)
    gleich = np.tile(np.asarray(nachfrage, dtype=float) / T, (T, 1))
    p = (1.0 - mischung) * block + mischung * gleich
    if p.size and p.sum(axis=1).max() > 1.0 + 1e-9:
        raise ValueError("mehr als eine Anfrage je Periode: zu wenige Perioden für diese Nachfrage")
    return p


def mit_prognosefehler(p: np.ndarray, fehler_prozent: float) -> np.ndarray:
    """Geglaubte Prognose: alle Periodenwahrscheinlichkeiten mit demselben Faktor 1 + Fehler/100 (die Buchungskurve selbst bleibt gleich)."""
    if fehler_prozent == 0:
        return p
    g = p * (1.0 + fehler_prozent / 100.0)
    if g.size and (g.min() < 0 or g.sum(axis=1).max() > 1.0 + 1e-9):
        raise ValueError("mit diesem Fehler gäbe es mehr als eine Anfrage je Periode")
    return g
