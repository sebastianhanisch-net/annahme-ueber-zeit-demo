"""Kleine Einheiten an der Mini-Instanz (Handrechnung), dazu der Zweig-Test: jede Variante weicht irgendwo ab."""

import numpy as np
import pytest

import aaz_dp as DP
import aaz_folge as F
import aaz_profil as P
import aaz_regeln as R
import aaz_welt as W
from conftest import MINI_C, MINI_PREISE, mini_profil


# --- Profil ------------------------------------------------------------------------------------------------------------------------------------

def test_perioden_der_basisaufgabe():
    assert P.perioden(30.0, 20) == 43          # ceil(30 / 0,7)
    assert P.perioden(22.5, 20) == 43          # unter Last 1,5 bleibt die Zahl
    assert P.perioden(40.0, 20) == 58          # ceil(40 / 0,7)


@pytest.mark.parametrize("mischung", [0.0, 0.25, 0.5, 1.0])
@pytest.mark.parametrize("reihenfolge", P.REIHENFOLGEN)
def test_profil_haelt_die_nachfrage_je_klasse_und_hoechstens_eine_anfrage(mischung, reihenfolge):
    p = P.profil((6, 9, 15), 43, mischung, reihenfolge)
    assert p.shape == (43, 3)
    assert p.sum(axis=0) == pytest.approx([6, 9, 15])
    assert p.sum(axis=1).max() <= 1 + 1e-9 and p.min() >= 0


def test_mischung_null_sind_bloecke_billig_vor_teuer():
    p = P.profil((1, 1, 2), 8, 0.0)             # Blocklängen 2, 2, 4 (billigste Klasse zuerst)
    assert p[:4, 2] == pytest.approx([0.5] * 4) and p[:4, :2].sum() == 0
    assert p[4:6, 1] == pytest.approx([0.5] * 2) and p[6:, 0] == pytest.approx([0.5] * 2)
    teuer = P.profil((1, 1, 2), 8, 0.0, P.TEUER_ZUERST)
    assert teuer[:2, 0] == pytest.approx([0.5] * 2) and teuer[4:, 2] == pytest.approx([0.5] * 4)


def test_blockgrenze_mitten_in_der_periode_wird_geteilt():
    p = P.profil((1, 1, 1), 4, 0.0)             # Blocklänge 4/3: Periode 1 enthält 1/3 Klasse 2
    assert p[1, 2] == pytest.approx(1 / 3 * 3 / 4) and p[1, 1] == pytest.approx(2 / 3 * 3 / 4)


def test_mischung_eins_ist_gleichmaessig_und_unabhaengig_von_der_reihenfolge():
    a = P.profil((6, 9, 15), 43, 1.0)
    assert np.allclose(a, np.array([6, 9, 15]) / 43)
    assert np.array_equal(a, P.profil((6, 9, 15), 43, 1.0, P.TEUER_ZUERST))


def test_prognosefehler_skaliert_alle_wahrscheinlichkeiten():
    p = P.profil((6, 9, 15), 43, 0.5)
    assert np.allclose(P.mit_prognosefehler(p, -20), 0.8 * p)
    assert P.mit_prognosefehler(p, 0) is p
    with pytest.raises(ValueError):
        P.mit_prognosefehler(np.full((2, 3), 0.3), 20)          # 0,9 * 1,2 > 1


def test_profil_lehnt_ungueltiges_ab():
    with pytest.raises(ValueError):
        P.profil((30, 30, 30), 43, 1.0)         # mehr als eine Anfrage je Periode
    with pytest.raises(ValueError):
        P.profil((1, 1, 1), 5, 1.5)
    with pytest.raises(ValueError):
        P.bloecke((1, 1, 1), 5, "quer")


# --- DP ----------------------------------------------------------------------------------------------------------------------------------------

def test_wert_des_letzten_platzes_500_und_650():
    w0 = np.zeros(2)
    w1 = DP.dp_schritt(w0, [0.3, 0.5, 0.0], MINI_PREISE)
    assert w1[1] == pytest.approx(500.0)                       # 0,3 * 1000 + 0,5 * 400
    w2 = DP.dp_schritt(w1, [0.3, 0.5, 0.0], MINI_PREISE)
    assert w2[1] == pytest.approx(650.0)                       # 500 + 0,3 * (1000 - 500) + 0,5 * 0
    assert not DP.annehmen(400.0, w1, 1)                       # 400 < 500: Klasse 2 wird abgelehnt
    assert DP.annehmen(400.0, w0, 1) and DP.annehmen(400.0, w1, 0) is False


def test_dp_der_mini_instanz(mini):
    preise, p, C = mini
    e = DP.loese(preise, p, C)
    assert e.wert == pytest.approx(1220.0)
    assert e.werte.shape == (4, 3) and np.all(e.werte[-1] == 0)
    assert DP.wert_der_politik(preise, p, e.werte, C) == pytest.approx(1220.0)
    # mit zwei freien Plätzen am Anfang annehmen, mit einem Platz erst in der letzten Periode
    assert DP.annehmen(400.0, e.werte[1], 2) and not DP.annehmen(400.0, e.werte[2], 1) and DP.annehmen(400.0, e.werte[3], 1)


def test_verlust_prozent():
    assert DP.verlust_prozent(1220.0, 1180.0) == pytest.approx(100 * 40 / 1220)
    assert DP.verlust_prozent(0.0, 0.0) == 0.0


# --- Regeln ------------------------------------------------------------------------------------------------------------------------------------

def test_die_zwei_lesarten_auf_der_folge_des_handbeispiels():
    """C = 2, Schutzniveau 1: Erst bucht Klasse 1, dann Klasse 2. Theft lehnt ab, die Buchungsgrenze nimmt an."""
    folge = [0, 1]
    th = F.spiele_theft(folge, MINI_PREISE, 2, (1, 1))
    gr = F.spiele_grenze(folge, MINI_PREISE, 2, (1, 1))
    assert th.angenommen == (True, False) and th.erloes == 1000.0
    assert gr.angenommen == (True, True) and gr.erloes == 1400.0 and gr.je_klasse == (1, 1, 0)
    assert R.annehmen_theft(1, 1, (1, 1)) is False and R.annehmen_theft(2, 1, (1, 1)) is True
    assert R.kontingente(2, (1, 1)) == (1, 1)
    assert R.annehmen_grenze(1, 1, 1, 1) is True and R.annehmen_grenze(1, 1, 0, 0) is False
    assert R.buche_grenze(2, 0, 1, 1) == (1, 1, 1) and R.buche_grenze(2, 1, 1, 1) == (1, 0, 1) and R.buche_grenze(2, 2, 1, 1) == (1, 0, 0)
    assert not R.annehmen_theft(0, 0, (0, 0)) and not R.annehmen_grenze(0, 0, 5, 5)


def test_klasse_3_braucht_beide_kontingente():
    assert R.annehmen_grenze(3, 2, 1, 1) and not R.annehmen_grenze(3, 2, 0, 1) and not R.annehmen_grenze(3, 2, 1, 0)
    assert R.annehmen_grenze(3, 1, 1, 0)                    # Klasse 2 fragt r3 nicht


def test_werte_des_handbeispiels(mini):
    preise, p, C = mini
    assert R.wert_theft(preise, p, C, (0, 0)) == pytest.approx(1180.0)
    assert R.wert_theft(preise, p, C, (1, 1)) == pytest.approx(1076.0)
    assert R.wert_grenze(preise, p, C, (1, 1)) == pytest.approx(1115.0)
    assert R.wert_grenze(preise, p, C, (0, 0)) == pytest.approx(1180.0)


def test_monoton_und_paare():
    assert R.monoton((5, 3)) == (5, 5) and R.monoton((3, 5)) == (3, 5)
    assert len(R.paare(20)) == 231
    assert all(a <= b for a, b in R.paare(7)) and len(R.paare(0)) == 1


def test_bestes_paar_ist_mindestens_so_gut_wie_jedes_andere():
    a = W.BASIS
    p = a.profil(0.5)
    y = R.paare(a.C)
    for werte in (R.werte_theft(a.preise, p, a.C, y), R.werte_grenze(a.preise, p, a.C, y)):
        i = R.bestes_paar(y, werte)
        assert werte[i] >= werte.max() - 1e-6
    # Gleichstand: das lexikografisch kleinste Paar
    assert R.bestes_paar(y, np.ones(len(y))) == 0


def test_abschnitte():
    assert R.abschnitts_starts(43, 1) == [0]
    assert R.abschnitts_starts(43, 2) == [0, 22]
    assert R.abschnitts_starts(43, 4) == [0, 11, 22, 32]
    assert R.abschnitts_starts(43, 0) == list(range(43)) == R.abschnitts_starts(43, 100)


def test_momente_ab_sind_summen_von_bernoulli_ankuenften():
    p = np.tile([0.25, 0.5, 0.0], (4, 1))
    assert R.momente_ab(p, 2) == [pytest.approx((0.5, 0.375)), pytest.approx((1.0, 0.5)), (0.0, 0.0)]


def test_emsr_niveaus_der_basisaufgabe():
    a = W.BASIS
    assert R.niveaus_emsr(a.preise, a.profil(0.0), a.C) == (6, 16)
    assert R.niveaus_emsr(a.preise, a.profil(1.0), a.C) == (5, 16)
    assert R.niveaus_emsr(a.preise, a.profil(1.0), a.C, ab=a.T) == (0, 0)


def test_neurechnen_einmal_ist_die_feste_regel_und_je_periode_ist_die_lesart_egal():
    a = W.BASIS
    p = a.profil(0.5)
    y = R.niveaus_emsr(a.preise, p, a.C)
    assert R.neu_theft(a.preise, p, p, a.C, 1) == pytest.approx(R.wert_theft(a.preise, p, a.C, y), rel=1e-12)
    assert R.neu_grenze(a.preise, p, p, a.C, 1) == pytest.approx(R.wert_grenze(a.preise, p, a.C, y), rel=1e-12)
    assert R.neu_theft(a.preise, p, p, a.C, 0) == pytest.approx(R.neu_grenze(a.preise, p, p, a.C, 0), rel=1e-12)


def test_zweig_theft_weicht_von_grenzen_ab_und_zwei_mal_von_jeder_periode():
    a = W.BASIS
    p = a.profil(1.0)
    y = R.niveaus_emsr(a.preise, p, a.C)
    assert abs(R.wert_theft(a.preise, p, a.C, y) - R.wert_grenze(a.preise, p, a.C, y)) > 100
    assert abs(R.neu_theft(a.preise, p, p, a.C, 2) - R.neu_theft(a.preise, p, p, a.C, 0)) > 100
    assert abs(R.neu_grenze(a.preise, p, p, a.C, 2) - R.neu_theft(a.preise, p, p, a.C, 2)) > 100


# --- Folge -------------------------------------------------------------------------------------------------------------------------------------

def test_folge_ist_reproduzierbar_und_zieht_nur_vorhandene_klassen():
    p = mini_profil(2000)
    a, b = F.ziehe_folge(p, 3), F.ziehe_folge(p, 3)
    assert a == b and a != F.ziehe_folge(p, 4)
    assert set(a) == {F.KEINE, 0, 1}                     # die leere dritte Klasse kommt nie
    assert a.count(0) / 2000 == pytest.approx(0.3, abs=0.04) and a.count(1) / 2000 == pytest.approx(0.5, abs=0.04)


def test_verlaeufe_zaehlen_erloes_und_klassen(mini):
    preise, p, C = mini
    folge = [1, F.KEINE, 0]
    v = F.spiele_dp(folge, preise, C, DP.loese(preise, p, C).werte)
    assert v.frei_vorher == (2, 1, 1) and v.erloes == 1400.0 and v.je_klasse == (1, 1, 0)
    neu = F.spiele_neu(folge, preise, C, [(1, 1), (0, 0), (0, 0)])
    assert neu.angenommen == (True, False, True) and neu.erloes == 1400.0


def test_mini_konstante(mini):
    assert MINI_C == 2
