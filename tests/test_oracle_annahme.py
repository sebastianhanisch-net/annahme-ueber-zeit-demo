"""Orakel gegen die Definition: jede Regel durch Aufzählung ALLER Anfragefolgen, Anfrage für Anfrage, mit Zählen der Buchungen je Klasse.

Nichts hier benutzt die Rückwärtsrechnungen, den Zustandsraum (r2, r3) oder die Annahmefunktionen der Demo: Theft zählt die freien Plätze, die Buchungsgrenzen
zählen die verkauften Plätze der Klassen 2 und 3 gegen C - y1 und der Klasse 3 gegen C - y2, wie in der Beschreibung."""

from functools import lru_cache
from itertools import product

import numpy as np
import pytest

import aaz_dp as DP
import aaz_regeln as R

PREISE = (1000.0, 600.0, 300.0)
KEINE = 3


def _folgen(p):
    T = len(p)
    for folge in product(range(4), repeat=T):
        w = 1.0
        for t, s in enumerate(folge):
            w *= p[t, s] if s < 3 else 1.0 - p[t].sum()
        yield w, folge


def aufzaehlen(p, C, nimmt, preise=PREISE):
    """Erwartungserlös einer Regel `nimmt(t, klasse, frei, verkauft_je_klasse, verlauf_seit_abschnitt)`."""
    gesamt = 0.0
    for w, folge in _folgen(p):
        verkauft, erloes = [0, 0, 0], 0.0
        for t, s in enumerate(folge):
            frei = C - sum(verkauft)
            if s == KEINE or frei == 0:
                continue
            if nimmt(t, s, frei, verkauft):
                verkauft[s] += 1
                erloes += preise[s]
        gesamt += w * erloes
    return gesamt


def theft_regel(y):
    def nimmt(t, s, frei, verkauft):
        return s == 0 or frei > y[s - 1]

    return nimmt


def grenze_regel(y, C):
    def nimmt(t, s, frei, verkauft):
        if s == 0:
            return True
        if verkauft[1] + verkauft[2] >= C - y[0]:
            return False
        return s == 1 or verkauft[2] < C - y[1]

    return nimmt


def _zufallsprofil(seed, T):
    gen = np.random.default_rng(seed)
    roh = gen.uniform(0.02, 0.3, (T, 3))
    return roh


def test_theft_und_grenzen_gegen_aufzaehlung():
    for seed in range(12):
        p = _zufallsprofil(seed, 5)
        gen = np.random.default_rng(100 + seed)
        C = int(gen.integers(1, 4))
        y1 = int(gen.integers(0, C + 1))
        y2 = int(gen.integers(y1, C + 1))
        assert R.wert_theft(PREISE, p, C, (y1, y2)) == pytest.approx(aufzaehlen(p, C, theft_regel((y1, y2))), abs=1e-8), (seed, C, y1, y2)
        assert R.wert_grenze(PREISE, p, C, (y1, y2)) == pytest.approx(aufzaehlen(p, C, grenze_regel((y1, y2), C)), abs=1e-8), (seed, C, y1, y2)


def test_alle_paare_zugleich_gegen_aufzaehlung():
    """Die eine Rückwärtsrechnung über (frei, r2, r3) liefert den Wert für jedes Paar."""
    p = _zufallsprofil(5, 5)
    C = 3
    y = R.paare(C)
    th, gr = R.werte_theft(PREISE, p, C, y), R.werte_grenze(PREISE, p, C, y)
    for i, (y1, y2) in enumerate(y):
        assert th[i] == pytest.approx(aufzaehlen(p, C, theft_regel((y1, y2))), abs=1e-8)
        assert gr[i] == pytest.approx(aufzaehlen(p, C, grenze_regel((y1, y2), C)), abs=1e-8)


def _neu_regel_theft(niveaus):
    def nimmt(t, s, frei, verkauft):
        return s == 0 or frei > niveaus[t][s - 1]

    return nimmt


def _aufzaehlen_neu_grenze(p, C, starts, niveaus):
    """Buchungsgrenzen mit Neurechnen: je Abschnitt zählen die Verkäufe ab Abschnittsbeginn gegen die auf die freien Plätze angewandten Niveaus."""
    gesamt = 0.0
    for w, folge in _folgen(p):
        frei, erloes = C, 0.0
        for t, s in enumerate(folge):
            if t in starts:
                y = niveaus[t]
                frei_zu_beginn, billig, billigste = frei, 0, 0
            if s == KEINE or frei == 0:
                continue
            ja = s == 0 or (billig < frei_zu_beginn - y[0] and (s == 1 or billigste < frei_zu_beginn - y[1]))
            if ja:
                frei -= 1
                billig += s >= 1
                billigste += s == 2
                erloes += PREISE[s]
        gesamt += w * erloes
    return gesamt


@pytest.mark.parametrize("R_", [1, 2, 3, 0])
def test_neurechnen_gegen_aufzaehlung(R_):
    for seed in range(4):
        p = _zufallsprofil(20 + seed, 6) * 1.2
        glaube = p if seed % 2 == 0 else p * 0.8
        C = 3
        starts = R.abschnitts_starts(len(p), R_)
        niveaus = R.niveaus_je_periode(PREISE, glaube, C, R_)
        assert R.neu_theft(PREISE, p, glaube, C, R_) == pytest.approx(aufzaehlen(p, C, _neu_regel_theft(niveaus)), abs=1e-8)
        assert R.neu_grenze(PREISE, p, glaube, C, R_) == pytest.approx(_aufzaehlen_neu_grenze(p, C, starts, niveaus), abs=1e-8)


def _optimum_durch_verzweigung(p, C):
    """Optimaler Erwartungswert direkt aus der Definition: in jeder Periode mit jeder Anfrage das Bessere aus annehmen und ablehnen (Rekursion)."""
    T = len(p)

    @lru_cache(maxsize=None)
    def V(t, frei):
        if t == T:
            return 0.0
        bleibt = V(t + 1, frei)
        wert = (1.0 - p[t].sum()) * bleibt
        for j in range(3):
            nimm = PREISE[j] + V(t + 1, frei - 1) if frei else bleibt
            wert += p[t, j] * max(nimm, bleibt)
        return wert

    return V(0, C)


def test_dp_gegen_alle_deterministischen_regeln_auf_einer_winzinstanz():
    """C = 2, T = 3, zwei billige Klassen: alle Regeln (Periode, freie Plätze, Klasse) werden aufgezählt; keine schlägt die DP, die beste erreicht sie."""
    p = np.array([[0.2, 0.3, 0.3], [0.25, 0.3, 0.25], [0.3, 0.2, 0.2]])
    C, T = 2, 3
    dp = DP.loese(PREISE, p, C).wert
    schluessel = [(t, x, j) for t in range(T) for x in range(1, C + 1) for j in (1, 2)]
    beste = 0.0
    for bits in product((False, True), repeat=len(schluessel)):
        tafel = dict(zip(schluessel, bits))
        v = aufzaehlen(p, C, lambda t, s, frei, verkauft, tafel=tafel: s == 0 or tafel[(t, frei, s)])
        beste = max(beste, v)
        assert v <= dp + 1e-9
    assert beste == pytest.approx(dp, abs=1e-8)


def test_dp_gegen_rekursion_aus_der_definition():
    for seed in range(8):
        p = _zufallsprofil(40 + seed, 6)
        C = 1 + seed % 4
        assert DP.loese(PREISE, p, C).wert == pytest.approx(_optimum_durch_verzweigung(p, C), abs=1e-8)


def test_dp_politik_unter_falscher_prognose_gegen_aufzaehlung():
    for seed in range(6):
        p = _zufallsprofil(60 + seed, 5)
        g = p * 1.3
        C = 2
        werte = DP.loese(PREISE, g, C).werte

        def regel(t, s, frei, verkauft, werte=werte):
            return PREISE[s] >= werte[t + 1, frei] - werte[t + 1, frei - 1] - 1e-9 * PREISE[s]

        assert DP.wert_der_politik(PREISE, p, werte, C) == pytest.approx(aufzaehlen(p, C, regel), abs=1e-8)


def test_blockfall_zeitabhaengige_dp_gleich_stufen_dp():
    """Billig zuerst mit ganzzahligen Blöcken: Die zeitabhängige DP (je Periode höchstens eine Anfrage) ist gleich der Stufen-DP je Klasse, bei der die Nachfrage
    jedes Blocks binomialverteilt ist (eigene Rechnung hier)."""
    T3, T2, T1, C = 6, 4, 3, 5
    q3, q2, q1 = 0.6, 0.5, 0.4
    p = np.zeros((T3 + T2 + T1, 3))
    p[:T3, 2], p[T3:T3 + T2, 1], p[T3 + T2:, 0] = q3, q2, q1

    def binom(n, q):
        out = np.array([1.0])
        for _ in range(n):
            out = np.convolve(out, [1 - q, q])
        return out

    V = np.zeros(C + 1)
    for preis, pmf in ((PREISE[0], binom(T1, q1)), (PREISE[1], binom(T2, q2)), (PREISE[2], binom(T3, q3))):
        neu = np.zeros(C + 1)
        for x in range(C + 1):
            best = -1.0
            for schutz in range(x + 1):
                wert = sum(w * (preis * min(d, x - schutz) + V[x - min(d, x - schutz)]) for d, w in enumerate(pmf))
                best = max(best, wert)
            neu[x] = best
        V = neu
    # Die Stufen-DP legt das Schutzniveau je Klasse vor dem Block fest; im Blockmodell ist das optimal.
    assert DP.loese(PREISE, p, C).wert == pytest.approx(V[C], rel=1e-12)


def test_je_periode_neu_ist_die_lesart_egal_auf_zufallsaufgaben():
    gen = np.random.default_rng(9)
    for _ in range(10):
        T, C = int(gen.integers(3, 9)), int(gen.integers(1, 6))
        p = gen.uniform(0.0, 0.33, (T, 3))
        assert R.neu_theft(PREISE, p, p, C, 0) == pytest.approx(R.neu_grenze(PREISE, p, p, C, 0), rel=1e-12, abs=1e-9)
