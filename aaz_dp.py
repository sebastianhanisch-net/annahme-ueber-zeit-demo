"""Zeitabhängige DP der Buchungsannahme (Original der Linie „Revenue Management und Preise“).

Modell: eine Abfahrt, C Plätze, n Buchungsklassen (Index 0 ist die teuerste). Die Buchungszeit hat T Perioden; in Periode t kommt mit Wahrscheinlichkeit
profil[t, j] eine Anfrage der Klasse j (je Periode höchstens eine, unabhängig über die Perioden). Eine angenommene Anfrage belegt einen Platz und bringt
den Preis der Klasse; eine abgelehnte ist verloren. Keine Stornos, keine Gruppen, kein Ausweichen auf andere Klassen. Risikoneutral.

`werte[t][x]` ist der erwartete Erlös ab Periode t bei x freien Plätzen (werte[T] ist null). In Periode t wird eine Anfrage angenommen, wenn ihr Preis
mindestens so hoch ist wie der Wertverlust werte[t+1][x] - werte[t+1][x-1] des Platzes.

Nur numpy und Standardbibliothek, ohne Streamlit und ohne andere Module der Demo: Kopien sind unverändert verwendbar."""

from dataclasses import dataclass

import numpy as np

TOLERANZ = 1e-9   # relativ zum Preis: bei Gleichstand wird angenommen


def wertverlust(w: np.ndarray, x: int) -> float:
    """Wert, den der x-te freie Platz in der Folgeperiode noch hat (x >= 1)."""
    return float(w[x] - w[x - 1])


def annehmen(preis: float, w_danach: np.ndarray, x: int) -> bool:
    """Annehmen, wenn ein Platz frei ist und der Preis mindestens dem Wertverlust entspricht."""
    return x > 0 and preis >= wertverlust(w_danach, x) - TOLERANZ * max(1.0, abs(preis))


def dp_schritt(w_danach: np.ndarray, p_t, preise) -> np.ndarray:
    """Wert vor einer Periode aus dem Wert danach: je Klasse der positive Teil von Preis minus Wertverlust, gewichtet mit ihrer Wahrscheinlichkeit."""
    w = np.array(w_danach, dtype=float)
    delta = w_danach[1:] - w_danach[:-1]
    for j, preis in enumerate(preise):
        if p_t[j] > 0:
            w[1:] += p_t[j] * np.maximum(preis - delta, 0.0)
    return w


@dataclass(frozen=True)
class DPErgebnis:
    wert: float          # erwarteter Erlös bei C freien Plätzen zu Beginn
    werte: np.ndarray    # Form (T+1, C+1)


def loese(preise, profil: np.ndarray, C: int) -> DPErgebnis:
    """Rückwärtsrechnung über alle Perioden."""
    preise = [float(p) for p in preise]
    T = len(profil)
    werte = np.zeros((T + 1, C + 1))
    for t in range(T - 1, -1, -1):
        werte[t] = dp_schritt(werte[t + 1], profil[t], preise)
    return DPErgebnis(float(werte[0, C]), werte)


def wert_der_politik(preise, profil_wahr: np.ndarray, werte_geglaubt: np.ndarray, C: int) -> float:
    """Erwarteter Erlös unter `profil_wahr`, wenn die Annahmeregel aus den (möglicherweise falschen) Werten `werte_geglaubt` kommt."""
    preise = [float(p) for p in preise]
    w = np.zeros(C + 1)
    for t in range(len(profil_wahr) - 1, -1, -1):
        delta_g = werte_geglaubt[t + 1, 1:] - werte_geglaubt[t + 1, :-1]
        delta = w[1:] - w[:-1]
        neu = w.copy()
        for j, preis in enumerate(preise):
            nimmt = preis >= delta_g - TOLERANZ * max(1.0, abs(preis))
            neu[1:] += profil_wahr[t, j] * np.where(nimmt, preis - delta, 0.0)
        w = neu
    return float(w[C])


def verlust_prozent(optimum: float, wert: float) -> float:
    """Verlust in Prozent des Optimums; ohne Erlös im Optimum gibt es nichts zu verlieren."""
    return 0.0 if optimum <= 0 else 100.0 * (optimum - wert) / optimum
