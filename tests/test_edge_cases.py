"""Randfälle der Kernroutinen: kleinste Größen, Gleichstände, inklusive Grenzen."""

import numpy as np
import pytest

import aaz_dp as DP
import aaz_evaluation as E
import aaz_folge as F
import aaz_profil as P
import aaz_regeln as R


def test_eine_periode_ein_platz():
    p = np.array([[0.5, 0.3, 0.2]])
    e = DP.loese((10.0, 6.0, 3.0), p, 1)
    assert e.wert == pytest.approx(0.5 * 10 + 0.3 * 6 + 0.2 * 3)
    assert R.wert_theft((10.0, 6.0, 3.0), p, 1, (1, 1)) == pytest.approx(5.0)       # y = 1 schließt die billigen Klassen
    assert R.wert_grenze((10.0, 6.0, 3.0), p, 1, (1, 1)) == pytest.approx(5.0)


def test_gleichstand_preis_gleich_wertverlust_wird_angenommen():
    assert DP.annehmen(5.0, np.array([0.0, 5.0]), 1)
    assert not DP.annehmen(4.999, np.array([0.0, 5.0]), 1)


def test_ohne_nachfrage_ist_alles_null():
    p = P.profil((0.0, 0.0, 0.0), 5, 1.0)
    assert DP.loese((10, 6, 3), p, 2).wert == 0.0
    assert R.niveaus_emsr((10, 6, 3), p, 2) == (0, 0)
    assert F.ziehe_folge(p, 1) == [F.KEINE] * 5


def test_grenzen_sind_inklusive():
    # Niveau gleich freie Plätze: Theft lehnt ab, ein Platz mehr: nimmt an
    assert not R.annehmen_theft(3, 1, (3, 3)) and R.annehmen_theft(4, 1, (3, 3))
    assert R.annehmen_grenze(1, 1, 1, 0) and not R.annehmen_grenze(1, 1, 0, 0)


def test_flaeche_hat_nan_unter_der_diagonale_und_das_beste_paar_ist_das_minimum():
    f = E.flaeche(E.Einstellung(C=5))
    assert np.isnan(f.theft[3, 1]) and not np.isnan(f.theft[1, 3])
    assert f.theft[f.paar_theft] == pytest.approx(np.nanmin(f.theft))
    assert f.grenze[f.paar_grenze] == pytest.approx(np.nanmin(f.grenze))


def test_leere_rasterauswahl_gibt_keine_kennzahlen():
    assert E.raster_kennzahlen([], "kein") == {"median": None, "p95": None, "anteil_ueber1": None}
    assert E.raster_zaehlungen([]) == (0, 0, 0)
