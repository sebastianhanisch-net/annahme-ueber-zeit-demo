"""Eine einzelne Buchungsfolge: Anfragen ziehen (eigener Zufallsgenerator) und jede Regel Anfrage für Anfrage nachspielen.

Die Folge dient der Anschauung; die Aussagen der Demo kommen aus den exakten Erwartungswerten, nicht aus einzelnen Folgen."""

from dataclasses import dataclass

import aaz_dp as DP
import aaz_regeln as R
from aaz_rng import SplitMix64

KEINE = -1   # Periode ohne Anfrage


def ziehe_folge(profil, seed: int) -> list:
    """Je Periode die Klasse der Anfrage (0 = teuerste) oder KEINE, gezogen aus `profil`."""
    rng = SplitMix64(seed)
    folge = []
    for p_t in profil:
        u = rng.random()
        acc, klasse = 0.0, KEINE
        for j, p in enumerate(p_t):
            acc += float(p)
            if u < acc:
                klasse = j
                break
        folge.append(klasse)
    return folge


@dataclass(frozen=True)
class Verlauf:
    angenommen: tuple      # je Periode True/False (False auch ohne Anfrage)
    frei_vorher: tuple     # freie Plätze vor der Periode
    erloes: float
    je_klasse: tuple       # angenommene Anfragen je Klasse


def _verlauf(folge, preise, entscheide, C: int) -> Verlauf:
    """Gemeinsames Gerüst: `entscheide(t, klasse, frei)` liefert True oder False und führt den eigenen Zustand selbst."""
    frei, erloes = C, 0.0
    angenommen, frei_vorher, je_klasse = [], [], [0] * len(preise)
    for t, klasse in enumerate(folge):
        frei_vorher.append(frei)
        ja = klasse != KEINE and entscheide(t, klasse, frei)
        angenommen.append(bool(ja))
        if ja:
            frei -= 1
            erloes += preise[klasse]
            je_klasse[klasse] += 1
    return Verlauf(tuple(angenommen), tuple(frei_vorher), erloes, tuple(je_klasse))


def spiele_theft(folge, preise, C: int, niveaus) -> Verlauf:
    return _verlauf(folge, preise, lambda t, j, frei: R.annehmen_theft(frei, j, niveaus), C)


def spiele_grenze(folge, preise, C: int, niveaus) -> Verlauf:
    zustand = list(R.kontingente(C, niveaus))

    def entscheide(t, j, frei):
        ja = R.annehmen_grenze(frei, j, *zustand)
        if ja:
            _, zustand[0], zustand[1] = R.buche_grenze(frei, j, *zustand)
        return ja

    return _verlauf(folge, preise, entscheide, C)


def spiele_neu(folge, preise, C: int, niveaus_je_periode) -> Verlauf:
    """Je Periode neu gerechnete Niveaus auf die freien Plätze (bei jeder Periode sind beide Lesarten gleich)."""
    return _verlauf(folge, preise, lambda t, j, frei: R.annehmen_theft(frei, j, niveaus_je_periode[t]), C)


def spiele_dp(folge, preise, C: int, werte) -> Verlauf:
    """DP-Politik aus der Werttafel `werte` (Form (T+1, C+1))."""
    return _verlauf(folge, preise, lambda t, j, frei: DP.annehmen(preise[j], werte[t + 1], frei), C)
