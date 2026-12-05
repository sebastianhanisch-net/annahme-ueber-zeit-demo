"""Permalink (Begrenzen und Einrasten), Presets und Zufalls-Seed-Button."""

import random
from dataclasses import dataclass

import streamlit as st

import aaz_constants as C
import aaz_profil as P


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    step: float | None = None
    options: tuple = ()


SETTING_SPECS = {
    "mischung_slider": SettingSpec("misch", float, C.MISCH_STD, C.MISCH_MIN, C.MISCH_MAX, C.MISCH_SCHRITT),
    "reihenfolge_radio": SettingSpec("folge", str, P.BILLIG_ZUERST, options=P.REIHENFOLGEN),
    "c_slider": SettingSpec("c", int, C.C_STD, C.C_MIN, C.C_MAX, 1),
    "last_slider": SettingSpec("last", float, C.LAST_STD, C.LAST_MIN, C.LAST_MAX, C.LAST_SCHRITT),
    "p2_slider": SettingSpec("p2", int, C.P2_STD, C.P2_MIN, C.P2_MAX, C.PREIS_SCHRITT),
    "p3_slider": SettingSpec("p3", int, C.P3_STD, C.P3_MIN, C.P3_MAX, C.PREIS_SCHRITT),
    "fehler_slider": SettingSpec("fehler", int, C.FEHLER_STD, C.FEHLER_MIN, C.FEHLER_MAX, C.FEHLER_SCHRITT),
    "seed_input": SettingSpec("seed", int, C.SEED_STD, 0, C.SEED_MAX, 1),
}
PRESET_KEYS = {
    "mischung": "mischung_slider", "reihenfolge": "reihenfolge_radio", "C": "c_slider", "last": "last_slider", "p2": "p2_slider",
    "p3": "p3_slider", "fehler": "fehler_slider", "seed": "seed_input",
}


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def einrasten(spec: SettingSpec, wert):
    """Auf die Reglergrenzen begrenzen und auf das Raster des Reglers einrasten (Permalinks von Hand)."""
    if spec.options:
        return wert if wert in spec.options else spec.default
    wert = min(spec.hi, max(spec.lo, wert))
    if spec.step:
        wert = spec.lo + round((wert - spec.lo) / spec.step) * spec.step
        wert = min(spec.hi, round(wert, 6))
    return spec.caster(wert)


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                wert = spec.caster(qp[spec.url_param])
                st.session_state[state_key] = einrasten(spec, wert)
            except (ValueError, TypeError, OverflowError):
                continue
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        if key in C.PRESETS[name]:
            st.session_state[state_key] = C.PRESETS[name][key]


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS mit dem Session State."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
