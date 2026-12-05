"""Eigenschaften auf Zufallsaufgaben und Randfälle."""

import numpy as np
import pytest

import aaz_dp as DP
import aaz_emsr as EMSR
import aaz_profil as P
import aaz_regeln as R
import aaz_welt as W
import aaz_werte as V

AUFGABEN = W.zufallsaufgaben(5, 12)


@pytest.mark.parametrize("i", range(len(AUFGABEN)))
def test_dp_ist_mindestens_so_gut_wie_jede_regel(i):
    a = AUFGABEN[i]
    for mischung, reihenfolge in ((0.0, P.BILLIG_ZUERST), (0.6, P.BILLIG_ZUERST), (1.0, P.BILLIG_ZUERST), (0.0, P.TEUER_ZUERST)):
        p = a.profil(mischung, reihenfolge)
        w = V.bewerte(a.preise, p, p, a.C)
        for name in V.REGELN:
            assert getattr(w, name) <= w.optimum * (1 + 1e-10), (name, mischung, reihenfolge)
        assert w.dp_glaube == pytest.approx(w.optimum, rel=1e-12)
        assert w.abg_theft >= w.emsr_theft - 1e-8 * w.optimum and w.abg_grenze >= w.emsr_grenze - 1e-8 * w.optimum
        assert w.abg_theft >= w.kein - 1e-8 * w.optimum and w.abg_grenze >= w.kein - 1e-8 * w.optimum


@pytest.mark.parametrize("i", range(6))
def test_niveaus_null_sind_in_beiden_lesarten_kein_schutz(i):
    a = AUFGABEN[i]
    p = a.profil(0.7)
    kein = R.wert_theft(a.preise, p, a.C, (0, 0))
    assert R.wert_grenze(a.preise, p, a.C, (0, 0)) == pytest.approx(kein, rel=1e-12)


@pytest.mark.parametrize("i", range(6))
def test_billig_zuerst_sind_die_lesarten_fester_niveaus_gleich(i):
    a = AUFGABEN[i]
    p = a.profil(0.0)
    for y in ((0, a.C // 2), (a.C // 3, a.C), (2, 5)):
        assert R.wert_theft(a.preise, p, a.C, y) == pytest.approx(R.wert_grenze(a.preise, p, a.C, y), rel=1e-10)


def test_zwei_klassen_im_blockfall_sind_die_lesarten_gleich():
    p = P.profil((0.0, 9.0, 15.0), 43, 0.0)     # Klasse 1 kommt nie
    for y in (0, 4, 11):
        assert R.wert_theft((1000, 600, 300), p, 20, (0, y)) == pytest.approx(R.wert_grenze((1000, 600, 300), p, 20, (0, y)), rel=1e-12)


def test_teuer_zuerst_ist_alles_annehmen_optimal():
    for a in AUFGABEN:
        p = a.profil(0.0, P.TEUER_ZUERST)
        assert R.wert_theft(a.preise, p, a.C, (0, 0)) == pytest.approx(DP.loese(a.preise, p, a.C).wert, rel=1e-12)


@pytest.mark.parametrize("C", [0, 1])
def test_kapazitaet_null_und_eins(C):
    a = W.Aufgabe((1000.0, 600.0, 300.0), (1.0, 1.0, 1.0), C, 8)
    p = a.profil(1.0)
    w = V.bewerte(a.preise, p, p, C)
    assert w.optimum >= 0 and all(w.verlust(getattr(w, n)) >= -1e-9 for n in V.REGELN)
    if C == 0:
        assert w.optimum == 0 and w.verlust(w.kein) == 0.0


def test_niveau_mindestens_c_schliesst_die_billigen_klassen():
    p = P.profil((2.0, 2.0, 2.0), 12, 1.0)
    nur_teuer = R.wert_theft((1000, 600, 300), P.profil((2.0, 0.0, 0.0), 12, 1.0), 4, (0, 0))
    for y in ((4, 4), (9, 9)):
        assert R.wert_theft((1000, 600, 300), p, 4, y) == pytest.approx(nur_teuer, rel=1e-12)
        assert R.wert_grenze((1000, 600, 300), p, 4, y) == pytest.approx(nur_teuer, rel=1e-12)


def test_gleiche_preise_ist_alles_annehmen_optimal():
    preise = (500.0, 500.0, 500.0)
    p = P.profil((2.0, 3.0, 4.0), 20, 1.0)
    w = V.bewerte(preise, p, p, 5)
    assert w.verlust(w.kein) == pytest.approx(0.0, abs=1e-9) and w.niveaus_emsr == (0, 0)
    assert w.paar_theft == (0, 0)


def test_leere_perioden_und_klasse_ohne_nachfrage():
    p = P.profil((1.0, 0.0, 2.0), 40, 0.0)
    assert p.sum(axis=1).min() < 1e-12 or p.sum() == pytest.approx(3.0)
    w = V.bewerte((1000, 600, 300), p, p, 3)
    assert w.optimum > 0 and w.niveaus_emsr[1] >= w.niveaus_emsr[0]


def test_littlewood_konvention_groesstes_y_mit_wahrscheinlichkeit_groesser():
    # P(D1 >= 1) = 0,5 ist nicht > 0,5: Niveau 0
    assert EMSR.littlewood([0.5, 0.5], 1000, 500) == 0 and EMSR.littlewood([0.5, 0.5], 1000, 499) == 1


@pytest.mark.parametrize("C", [5, 25])
@pytest.mark.parametrize("last", [75.0, 200.0])
def test_reglerraender_der_familie(C, last):
    a = W.familie(C, last / 100.0, 900, 100)
    p = a.profil(1.0)
    assert p.sum(axis=1).max() <= 0.7 + 1e-9
    P.mit_prognosefehler(p, 20)
    w = V.bewerte(a.preise, p, p, a.C)
    assert w.optimum > 0
    assert np.all(np.array([w.verlust(getattr(w, n)) for n in V.REGELN]) >= -1e-9)
