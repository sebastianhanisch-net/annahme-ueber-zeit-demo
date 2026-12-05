"""Regeln mit Schutzniveaus bei durcheinander kommenden Buchungen: zwei Lesarten, Vollsuche, Neurechnen.

Drei Klassen fest, Index 0 ist die teuerste. `niveaus` ist (y1, y2): y1 Plätze bleiben für Klasse 1 gegen die Klassen 2 und 3 frei, y2 >= y1 Plätze für die
Klassen 1 und 2 gegen Klasse 3.

* Theft-Lesart: Eine Anfrage der Klasse j >= 2 wird angenommen, wenn mehr als y_(j-1) Plätze frei sind. Teure Buchungen zehren nicht am Schutz.
* Buchungsgrenzen (Standard-Verschachtelung): Aus den Klassen 2 und 3 zusammen werden höchstens C - y1 Plätze verkauft, aus Klasse 3 höchstens C - y2.
  Teure Buchungen füllen den für sie freigehaltenen Teil. Eingebaut als Restkontingente r2 (Klassen 2 und 3) und r3 (Klasse 3), die jede angenommene
  Buchung dieser Klassen verringert.

Der Zustand der Buchungsgrenzen ist (freie Plätze, r2, r3): Eine Rückwärtsrechnung darüber liefert den Wert für ALLE Niveaupaare zugleich.

Neurechnen: An R gleich weit verteilten Zeitpunkten (Beginn eines Abschnitts) werden EMSR-b-Niveaus aus der Restnachfrage neu bestimmt und auf die dann
freien Plätze angewandt. Die Buchungsgrenzen zählen ab Abschnittsbeginn.

Nur numpy und die Original-Module aaz_emsr (Kopie), keine Streamlit-Abhängigkeit."""

import numpy as np

import aaz_emsr as EMSR

ANZAHL_KLASSEN = 3
GLEICHSTAND = 1e-9    # relativ: Niveaupaare, deren Wert sich nicht mehr als so unterscheidet, gelten als gleich gut


# --- einzelne Entscheidungen -------------------------------------------------------------------------------------------------------------------

def monoton(niveaus) -> tuple:
    """Schutzniveaus nicht fallend machen: y2 ist mindestens y1."""
    y1, y2 = int(niveaus[0]), int(niveaus[1])
    return y1, max(y1, y2)


def annehmen_theft(frei: int, klasse: int, niveaus) -> bool:
    """Theft-Lesart: Klasse 1 (Index 0) nimmt jeden freien Platz, Klasse j+1 nur, wenn mehr als y_j Plätze frei sind."""
    if frei <= 0:
        return False
    return klasse == 0 or frei > niveaus[klasse - 1]


def kontingente(frei: int, niveaus) -> tuple:
    """Restkontingente (r2 für die Klassen 2 und 3, r3 für Klasse 3), wenn `frei` Plätze frei sind."""
    return max(frei - niveaus[0], 0), max(frei - niveaus[1], 0)


def annehmen_grenze(frei: int, klasse: int, r2: int, r3: int) -> bool:
    """Buchungsgrenzen: Klasse 2 braucht Restkontingent r2, Klasse 3 braucht r2 und r3."""
    if frei <= 0:
        return False
    if klasse == 0:
        return True
    return r2 > 0 and (klasse == 1 or r3 > 0)


def buche_grenze(frei: int, klasse: int, r2: int, r3: int) -> tuple:
    """Zustand nach einer angenommenen Buchung (frei, r2, r3): teure Buchungen zehren an keinem Kontingent."""
    return frei - 1, r2 - (klasse >= 1), r3 - (klasse == 2)


# --- Rückwärtsschritte -------------------------------------------------------------------------------------------------------------------------

def theft_schritt(w_danach: np.ndarray, p_t, preise, y: np.ndarray) -> np.ndarray:
    """Eine Periode zurück für K Niveaupaare zugleich: w_danach (K, C+1), y (K, 2) die Niveaus in dieser Periode."""
    w = w_danach.copy()
    delta = w_danach[:, 1:] - w_danach[:, :-1]
    x = np.arange(1, w_danach.shape[1])[None, :]
    gewinn = p_t[0] * (preise[0] - delta)
    for j in (1, 2):
        if p_t[j] > 0:
            gewinn += p_t[j] * np.where(x > y[:, j - 1][:, None], preise[j] - delta, 0.0)
    w[:, 1:] += gewinn
    return w


def grenze_schritt(u_danach: np.ndarray, p_t, preise) -> np.ndarray:
    """Eine Periode zurück im Zustandsraum (freie Plätze, r2, r3), Achsen in dieser Reihenfolge."""
    u = u_danach.copy()
    if p_t[0] > 0:
        u[1:] += p_t[0] * (preise[0] + u_danach[:-1] - u_danach[1:])
    if p_t[1] > 0:
        u[1:, 1:, :] += p_t[1] * (preise[1] + u_danach[:-1, :-1, :] - u_danach[1:, 1:, :])
    if p_t[2] > 0:
        u[1:, 1:, 1:] += p_t[2] * (preise[2] + u_danach[:-1, :-1, :-1] - u_danach[1:, 1:, 1:])
    return u


def grenzen_tabelle(preise, profil: np.ndarray, w_ende: np.ndarray) -> np.ndarray:
    """Wert je (freie Plätze, r2, r3) vor den Perioden in `profil`, wenn danach je freie Plätze `w_ende` gilt. Form (C+1, C+1, C+1)."""
    n = len(w_ende)
    u = np.repeat(np.repeat(np.asarray(w_ende, dtype=float)[:, None, None], n, axis=1), n, axis=2)
    for t in range(len(profil) - 1, -1, -1):
        u = grenze_schritt(u, profil[t], preise)
    return u


# --- Werte fester Niveaus ----------------------------------------------------------------------------------------------------------------------

def paare(C: int) -> np.ndarray:
    """Alle verschachtelten Niveaupaare 0 <= y1 <= y2 <= C, in lexikografischer Reihenfolge."""
    return np.array([(a, b) for a in range(C + 1) for b in range(a, C + 1)], dtype=int)


def werte_theft(preise, profil: np.ndarray, C: int, y: np.ndarray) -> np.ndarray:
    """Erwarteter Erlös je Zeile von y (K, 2) in der Theft-Lesart."""
    w = np.zeros((len(y), C + 1))
    for t in range(len(profil) - 1, -1, -1):
        w = theft_schritt(w, profil[t], preise, y)
    return w[:, C]


def wert_theft(preise, profil: np.ndarray, C: int, niveaus) -> float:
    """Erwarteter Erlös eines festen Niveaupaars in der Theft-Lesart."""
    return float(werte_theft(preise, profil, C, np.array([monoton(niveaus)]))[0])


def wert_theft_je_periode(preise, profil: np.ndarray, C: int, niveaus_je_periode) -> float:
    """Erwarteter Erlös, wenn in Periode t die Niveaus niveaus_je_periode[t] gelten (Theft-Lesart)."""
    w = np.zeros((1, C + 1))
    for t in range(len(profil) - 1, -1, -1):
        w = theft_schritt(w, profil[t], preise, np.array([niveaus_je_periode[t]]))
    return float(w[0, C])


def werte_grenze(preise, profil: np.ndarray, C: int, y: np.ndarray) -> np.ndarray:
    """Erwarteter Erlös je Zeile von y (K, 2) als Buchungsgrenzen (eine Rückwärtsrechnung für alle Zeilen)."""
    u = grenzen_tabelle(preise, profil, np.zeros(C + 1))
    y = np.asarray(y)
    return u[C, np.maximum(C - y[:, 0], 0), np.maximum(C - y[:, 1], 0)]


def wert_grenze(preise, profil: np.ndarray, C: int, niveaus) -> float:
    """Erwarteter Erlös eines festen Niveaupaars als Buchungsgrenzen."""
    return float(werte_grenze(preise, profil, C, np.array([monoton(niveaus)]))[0])


def bestes_paar(y: np.ndarray, werte: np.ndarray) -> int:
    """Index des besten Paars; unter gleich guten (relativer Abstand höchstens 1e-9) das lexikografisch kleinste."""
    spitze = float(werte.max())
    gut = np.nonzero(werte >= spitze - GLEICHSTAND * max(1.0, abs(spitze)))[0]
    return int(gut[0])


# --- EMSR-b und Neurechnen ---------------------------------------------------------------------------------------------------------------------

def momente_ab(profil: np.ndarray, ab: int) -> list:
    """(Mittel, Varianz) der Nachfrage je Klasse in den Perioden ab..T-1: Summe unabhängiger Bernoulli-Ankünfte."""
    rest = profil[ab:]
    return [(float(rest[:, j].sum()), float((rest[:, j] * (1.0 - rest[:, j])).sum())) for j in range(profil.shape[1])]


def niveaus_emsr(preise, profil: np.ndarray, C: int, ab: int = 0) -> tuple:
    """EMSR-b aus der Nachfrage ab Periode `ab`, nicht fallend gemacht und auf 0..C begrenzt."""
    y = EMSR.emsr_b(preise, momente_ab(profil, ab), C)
    return monoton(y)


def abschnitts_starts(T: int, R: int) -> list:
    """Beginn der R gleich langen Abschnitte (R = 0 oder R >= T: jede Periode). Halbe Perioden werden aufgerundet."""
    if R <= 0 or R >= T:
        return list(range(T))
    return sorted({(2 * i * T + R) // (2 * R) for i in range(R)})


def niveaus_je_periode(preise, glaube: np.ndarray, C: int, R: int) -> list:
    """EMSR-b-Niveaus je Periode, wenn R-mal aus der Restnachfrage neu gerechnet wird."""
    T = len(glaube)
    starts = abschnitts_starts(T, R)
    out = [None] * T
    for a, b in zip(starts, starts[1:] + [T]):
        y = niveaus_emsr(preise, glaube, C, a)
        out[a:b] = [y] * (b - a)
    return out


def neu_theft(preise, profil: np.ndarray, glaube: np.ndarray, C: int, R: int) -> float:
    """R-mal neu gerechnet, Theft-Lesart: Niveaus aus `glaube`, bewertet auf `profil`."""
    return wert_theft_je_periode(preise, profil, C, niveaus_je_periode(preise, glaube, C, R))


def neu_grenze(preise, profil: np.ndarray, glaube: np.ndarray, C: int, R: int) -> float:
    """R-mal neu gerechnet, als Buchungsgrenzen: je Abschnitt neue Kontingente auf die dann freien Plätze."""
    T = len(profil)
    starts = abschnitts_starts(T, R)
    w = np.zeros(C + 1)
    cap = np.arange(C + 1)
    for a, b in reversed(list(zip(starts, starts[1:] + [T]))):
        y1, y2 = niveaus_emsr(preise, glaube, C, a)
        u = grenzen_tabelle(preise, profil[a:b], w)
        w = u[cap, np.maximum(cap - y1, 0), np.maximum(cap - y2, 0)]
    return float(w[C])
