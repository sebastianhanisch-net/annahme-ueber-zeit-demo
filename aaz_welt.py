"""Aufgaben: die Basisaufgabe und ihre Varianten (erfundene Zahlen) sowie die Zufallsaufgaben des Rasters (SplitMix64).

Eine Aufgabe ist (Preise, erwartete Nachfrage je Klasse, Plätze C, Perioden T). Index 0 ist die teuerste Klasse."""

from dataclasses import dataclass

import aaz_profil as P
from aaz_rng import SplitMix64

PREIS_1 = 1000.0
ANTEILE = (0.2, 0.3, 0.5)      # Anteile der Klassen an der erwarteten Nachfrage (Basisfamilie: 6 / 9 / 15 bei 30 Anfragen)


@dataclass(frozen=True)
class Aufgabe:
    preise: tuple
    nachfrage: tuple
    C: int
    T: int

    @property
    def last(self) -> float:
        """Erwartete Nachfrage je Platz."""
        return sum(self.nachfrage) / self.C if self.C else 0.0

    def profil(self, mischung: float = 1.0, reihenfolge: str = P.BILLIG_ZUERST):
        return P.profil(self.nachfrage, self.T, mischung, reihenfolge)


def familie(C: int, last: float, p2: float, p3: float) -> Aufgabe:
    """Aufgabe der Basisfamilie: C Plätze, erwartete Nachfrage last · C im Verhältnis 20/30/50, Preise 1000 / p2 / p3."""
    summe = last * C
    nachfrage = tuple(round(a * summe, 9) for a in ANTEILE)
    return Aufgabe((PREIS_1, float(p2), float(p3)), nachfrage, int(C), P.perioden(summe, C))


BASIS = familie(20, 1.5, 600, 300)                 # 1000/600/300, Nachfrage 6/9/15, 43 Perioden
TEURERE_UNTEN = familie(20, 1.5, 750, 500)
WENIG_LAST = familie(20, 1.125, 600, 300)          # Nachfrage 4,5/6,75/11,25
TEURERE_UNTEN_WENIG_LAST = familie(20, 1.125, 750, 500)
VARIANTEN = (("1000/600/300, 6/9/15", BASIS), ("1000/750/500, 6/9/15", TEURERE_UNTEN),
             ("1000/600/300, 4,5/6,75/11,25", WENIG_LAST), ("1000/750/500, 4,5/6,75/11,25", TEURERE_UNTEN_WENIG_LAST))


# --- Zufallsaufgaben ---------------------------------------------------------------------------------------------------------------------------
RASTER_C = (10, 25)
RASTER_LAST = (0.9, 2.0)
RASTER_PREIS = (0.2, 0.9)     # untere zwei Preise als Anteil des höchsten Preises
RASTER_DIRICHLET = 3          # Anteile: Dirichlet(3, 3, 3)


def _gamma_ganz(rng: SplitMix64, k: int) -> float:
    """Gamma(k, 1) als Summe von k Exponentialzahlen (plattformfest über aaz_rng)."""
    return sum(rng.expovariate(1.0) for _ in range(k))


def zufallsaufgabe(rng: SplitMix64) -> Aufgabe:
    """C gleichverteilt in 10..25, zwei untere Preise gleichverteilt in 200..900 (geordnet), Nachfrage je Platz 0,9 bis 2,0, Anteile Dirichlet(3,3,3),
    Perioden ceil(Nachfrage / 0,7)."""
    lo, hi = RASTER_C
    C = lo + rng.below(hi - lo + 1)
    unten = [PREIS_1 * (RASTER_PREIS[0] + (RASTER_PREIS[1] - RASTER_PREIS[0]) * rng.random()) for _ in range(2)]
    p2, p3 = max(unten), min(unten)
    last = RASTER_LAST[0] + (RASTER_LAST[1] - RASTER_LAST[0]) * rng.random()
    g = [_gamma_ganz(rng, RASTER_DIRICHLET) for _ in range(3)]
    summe = last * C
    nachfrage = tuple(summe * x / sum(g) for x in g)
    T = max(1, -int(-summe // P.MAX_JE_PERIODE))
    return Aufgabe((PREIS_1, p2, p3), nachfrage, C, T)


def zufallsaufgaben(seed: int, n: int) -> list:
    rng = SplitMix64(seed)
    return [zufallsaufgabe(rng) for _ in range(n)]
