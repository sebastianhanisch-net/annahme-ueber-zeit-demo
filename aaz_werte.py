"""Alle Regeln an einer Aufgabe bewerten: exakte Erwartungswerte und Verluste in Prozent der zeitabhängigen DP desselben Ankunftsprozesses.

`profil` ist die Wahrheit, `glaube` die Prognose, aus der die Regeln ihre Niveaus oder Werte rechnen (ohne Fehler dasselbe). Bewertet wird immer auf
der Wahrheit, Bezugsgröße ist immer die DP mit richtiger Prognose."""

from dataclasses import dataclass

import numpy as np

import aaz_dp as DP
import aaz_regeln as R

NEU_STUFEN = (1, 2, 4, 8, 0)        # Zahl der Berechnungen; 1 = einmal vor Buchungsbeginn, 0 = in jeder Periode
FEHLER_STUFEN = (-20, -10, 0, 10, 20)


@dataclass(frozen=True)
class Abstimmung:
    """Vollsuche über alle verschachtelten Paare auf der Prognose, je Lesart."""
    paare: np.ndarray          # (K, 2)
    theft: np.ndarray          # Wert je Paar auf der Prognose
    grenze: np.ndarray
    paar_theft: tuple
    paar_grenze: tuple


def abstimmen(preise, glaube, C: int) -> Abstimmung:
    y = R.paare(C)
    th = R.werte_theft(preise, glaube, C, y)
    gr = R.werte_grenze(preise, glaube, C, y)
    i, j = R.bestes_paar(y, th), R.bestes_paar(y, gr)
    return Abstimmung(y, th, gr, (int(y[i, 0]), int(y[i, 1])), (int(y[j, 0]), int(y[j, 1])))


@dataclass(frozen=True)
class Werte:
    """Erwartungserlöse auf der Wahrheit; `optimum` ist die DP mit richtiger Prognose."""
    optimum: float
    kein: float
    emsr_theft: float
    emsr_grenze: float
    abg_theft: float
    abg_grenze: float
    neu_theft: float           # je Periode neu
    neu_grenze: float
    dp_glaube: float           # DP-Politik der Prognose
    niveaus_emsr: tuple
    paar_theft: tuple
    paar_grenze: tuple

    def verlust(self, wert: float) -> float:
        return DP.verlust_prozent(self.optimum, wert)


REGELN = ("kein", "emsr_theft", "emsr_grenze", "abg_theft", "abg_grenze", "neu_theft", "neu_grenze", "dp_glaube")


def bewerte(preise, profil, glaube, C: int) -> Werte:
    """Alle Regeln an einer Aufgabe."""
    opt = DP.loese(preise, profil, C)
    glaube_dp = opt if glaube is profil else DP.loese(preise, glaube, C)
    y = R.niveaus_emsr(preise, glaube, C)
    ab = abstimmen(preise, glaube, C)
    return Werte(
        optimum=opt.wert,
        kein=R.wert_theft(preise, profil, C, (0, 0)),
        emsr_theft=R.wert_theft(preise, profil, C, y),
        emsr_grenze=R.wert_grenze(preise, profil, C, y),
        abg_theft=R.wert_theft(preise, profil, C, ab.paar_theft),
        abg_grenze=R.wert_grenze(preise, profil, C, ab.paar_grenze),
        neu_theft=R.neu_theft(preise, profil, glaube, C, 0),
        neu_grenze=R.neu_grenze(preise, profil, glaube, C, 0),
        dp_glaube=DP.wert_der_politik(preise, profil, glaube_dp.werte, C),
        niveaus_emsr=y,
        paar_theft=ab.paar_theft,
        paar_grenze=ab.paar_grenze,
    )


def verluste(w: Werte) -> dict:
    return {name: w.verlust(getattr(w, name)) for name in REGELN}


def neurechnen(preise, profil, glaube, C: int, stufen=NEU_STUFEN) -> dict:
    """Verlust je Zahl der Berechnungen für beide Lesarten: {R: (Theft, Grenzen)}."""
    opt = DP.loese(preise, profil, C).wert
    out = {}
    for k in stufen:
        out[k] = (DP.verlust_prozent(opt, R.neu_theft(preise, profil, glaube, C, k)),
                  DP.verlust_prozent(opt, R.neu_grenze(preise, profil, glaube, C, k)))
    return out
