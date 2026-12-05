"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


# --- Zusätze dieser Demo ---------------------------------------------------------------------------------------------------------------------

import pytest  # noqa: E402

import aaz_constants as C  # noqa: E402


def _ohne_fehler(at):
    assert not at.exception, [str(e) for e in at.exception]
    return at


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_zeigt_alle_abschnitte(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    _ohne_fehler(at)
    ueberschriften = [s.value for s in at.subheader]
    assert [u for u in ueberschriften if u.startswith("🔬 Experiment")] and len([u for u in ueberschriften if u.startswith("🔬")]) == 5
    assert "🚧 Wo die Annahmen enden" in ueberschriften
    assert any(e.label == "📐 Mathematische Formulierung" for e in at.expander)


@pytest.mark.parametrize("kante", ["min", "max"])
def test_alle_regler_zugleich_am_rand(kante):
    at = _fresh_app()
    for key in ("c_slider", "last_slider", "p2_slider", "p3_slider", "fehler_slider", "mischung_slider"):
        s = at.sidebar.slider(key=key)
        wert = s.min if kante == "min" else s.max
        s.set_value(type(s.value)(wert))
    at.run(timeout=TIMEOUT)
    _ohne_fehler(at)


@pytest.mark.parametrize("fehler", [-20, -10, 10, 20])
def test_jeder_prognosefehler_mit_teuer_zuerst(fehler):
    at = _fresh_app()
    at.sidebar.radio(key="reihenfolge_radio").set_value("teuer zuerst")
    at.sidebar.slider(key="mischung_slider").set_value(0.0)
    at.sidebar.slider(key="fehler_slider").set_value(fehler).run(timeout=TIMEOUT)
    _ohne_fehler(at)


def test_handpaar_wird_beim_verkleinern_der_kapazitaet_begrenzt_und_die_knoepfe_setzen_das_paar():
    at = _fresh_app()
    at.slider(key="e2_y1").set_value(15)
    at.slider(key="e2_y2").set_value(20).run(timeout=TIMEOUT)
    at.sidebar.slider(key="c_slider").set_value(5).run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert at.slider(key="e2_y1").value <= 5 and at.slider(key="e2_y2").value <= 5
    for knopf in ("knopf_bestes_theft", "knopf_bestes_grenze", "knopf_emsr"):
        at.button(key=knopf).click().run(timeout=TIMEOUT)
        _ohne_fehler(at)


def test_y2_unter_y1_wird_angehoben():
    at = _fresh_app()
    at.slider(key="e2_y1").set_value(10)
    at.slider(key="e2_y2").set_value(3).run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert any("y₂ darf nicht unter y₁" in c.value for c in at.caption)


def test_jeder_zeitplan_und_jede_rasterauswahl():
    at = _fresh_app()
    for wert in (1, 2, 4, 8, 0):
        at.select_slider(key="e3_stufe").set_value(wert).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for stufe in C.STUFEN_NAMEN:
        at.selectbox(key="e5_stufe").set_value(stufe).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for last in C.LAST_FILTER:
        for preis in C.PREIS_FILTER:
            at.selectbox(key="e5_last").set_value(last)
            at.selectbox(key="e5_preis").set_value(preis).run(timeout=TIMEOUT)
            _ohne_fehler(at)


def test_permalink_wird_begrenzt_und_eingerastet():
    at = AppTest.from_file(APP_PATH)
    at.query_params["c"] = "99"
    at.query_params["last"] = "113"
    at.query_params["folge"] = "quer"
    at.query_params["misch"] = "abc"
    at.run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert at.sidebar.slider(key="c_slider").value == 25 and at.sidebar.slider(key="last_slider").value == 112.5
    assert at.sidebar.radio(key="reihenfolge_radio").value == "billig zuerst" and at.sidebar.slider(key="mischung_slider").value == 1.0


def test_verdikte_der_standardansicht():
    at = _fresh_app()
    texte = [m.value for m in list(at.warning) + list(at.info) + list(at.success)]
    assert any(t.startswith("Dasselbe Niveaupaar (5 / 16) kostet in der Theft-Lesart 12,2 %") for t in texte)
    assert any(t.startswith("Bestes festes Paar, für diese Aufgabe gesucht: Theft 4,52 %") for t in texte)
    assert any(t.startswith("Je Periode neu gerechnet verliert die Regel 2,06 %") for t in texte)
    assert any(t.startswith("Mit richtiger Prognose") for t in texte)
