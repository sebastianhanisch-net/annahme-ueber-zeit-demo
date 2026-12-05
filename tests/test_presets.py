"""Presets und Permalink: vollständig, gültige Werte, Standard-Preset gleich Standardeinstellung, jedes Preset zeigt, was sein Name sagt."""

import pytest

import aaz_constants as C
import aaz_evaluation as E
import aaz_presets as P
import aaz_profil as PR


def _einstellung(name) -> E.Einstellung:
    return E.Einstellung(**C.PRESETS[name])


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_auf_dem_raster_der_regler():
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            assert P.einrasten(spec, preset[key]) == preset[key], (name, key)


def test_erstes_preset_ist_die_standardeinstellung():
    assert _einstellung(next(iter(C.PRESETS))) == E.Einstellung()
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_einrasten_begrenzt_und_rundet():
    s = P.SETTING_SPECS
    assert P.einrasten(s["c_slider"], 99) == 25 and P.einrasten(s["c_slider"], -3) == 5
    assert P.einrasten(s["last_slider"], 113.0) == 112.5
    assert P.einrasten(s["p2_slider"], 512) == 500 and P.einrasten(s["fehler_slider"], 14) == 10
    assert P.einrasten(s["mischung_slider"], 0.33) == pytest.approx(0.35)
    assert P.einrasten(s["reihenfolge_radio"], "quer") == PR.BILLIG_ZUERST


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laesst_sich_rechnen(name):
    a = E.analysiere(_einstellung(name))
    assert a.werte.optimum > 0 and len(a.folge) == a.aufgabe.T


def _verluste(name):
    w = E.analysiere(_einstellung(name)).werte
    return {n: w.verlust(getattr(w, n)) for n in ("kein", "emsr_theft", "emsr_grenze", "neu_theft")}


def test_gleichmaessig_zeigt_den_unterschied_der_lesarten():
    v = _verluste("Gleichmäßig")
    assert v["emsr_theft"] > v["emsr_grenze"] + 5


def test_halb_gemischt_liegt_dazwischen():
    v, g = _verluste("Halb gemischt"), _verluste("Gleichmäßig")
    assert 0.1 < v["emsr_theft"] - v["emsr_grenze"] < g["emsr_theft"] - g["emsr_grenze"]


def test_billig_zuerst_ist_der_fall_ohne_effekt():
    a = E.analysiere(_einstellung("Billig zuerst"))
    assert a.abweichungen() == []
    v = _verluste("Billig zuerst")
    assert abs(v["emsr_theft"] - v["emsr_grenze"]) < 1e-9
    assert E.verdict_lesart(v["kein"], v["emsr_theft"], v["emsr_grenze"], a.werte.niveaus_emsr)[0] == "info"


def test_wenig_last_beide_lesarten_schlechter_als_kein_schutz():
    v = _verluste("Wenig Last, gleichmäßig")
    assert v["emsr_theft"] > v["kein"] + 0.1 and v["emsr_grenze"] > v["kein"] + 0.1


def test_teuer_zuerst_kein_schutz_ist_optimal():
    v = _verluste("Teuer zuerst")
    assert v["kein"] < 1e-9 and v["emsr_theft"] > 10 and v["emsr_grenze"] > 1


def test_prognose_zu_niedrig_zeigt_den_fehler():
    s = _einstellung("Prognose 20 % zu niedrig")
    assert s.fehler == -20
    w = E.analysiere(s).werte
    assert w.verlust(w.dp_glaube) > 0.5 and w.verlust(w.neu_theft) > w.verlust(w.dp_glaube)


def test_standard_folge_zeigt_abweichende_entscheidungen():
    a = E.analysiere(E.Einstellung())
    assert len(a.abweichungen()) >= 3
