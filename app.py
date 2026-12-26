"""Wenn Buchungen durcheinander kommen - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Drei Buchungsklassen buchen gemischt statt in Blöcken: Dasselbe Schutzniveau kann als „Theft“-Regel oder als verschachtelte Buchungsgrenze gelesen werden.
Verglichen mit der zeitabhängigen DP desselben Ankunftsprozesses; dazu das beste feste Paar, Neurechnen, falsche Prognose und ein Raster aus Zufallsaufgaben.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import aaz_constants as C
import aaz_evaluation as E
import aaz_profil as P
import aaz_visualization as VIS
from aaz_format import niveaus, z
from aaz_layout import dunkles_design, kopf_css
from aaz_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Wenn Buchungen durcheinander kommen – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False, max_entries=30)
def _analyse(s):
    return E.analysiere(s)


@st.cache_data(show_spinner=False, max_entries=30)
def _kurve(s):
    return E.kurve_mischung(s)


@st.cache_data(show_spinner=False, max_entries=30)
def _flaeche(s):
    return E.flaeche(s)


@st.cache_data(show_spinner=False, max_entries=30)
def _neu(s):
    return E.neu_daten(s)


@st.cache_data(show_spinner=False, max_entries=30)
def _zeitplan(s, r):
    return E.neu_zeitplan(s, r)


@st.cache_data(show_spinner=False, max_entries=30)
def _prognosen(s):
    return E.prognose_tabelle(s)


@st.cache_data(show_spinner=False)
def _tabellen():
    return E.lade_tabellen()


def _tabelle(zeilen: list, **kw):
    st.dataframe(zeilen, width="stretch", hide_index=True, **kw)


def _verdikt(paar):
    art, text = paar
    getattr(st, art)(text)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in aaz_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Wenn Buchungen durcheinander kommen")
st.markdown(
    """
**Kommen billige und teure Buchungen gemischt statt billig zuerst, zählt, wie man ein Schutzniveau liest.** Ein Containerschiff hat **C Slots**
und drei **Buchungsklassen**. Ein **Schutzniveau** hält Plätze für die teureren Klassen frei. Man kann es als **Theft-Lesart** oder als
**Buchungsgrenze** anwenden. Verglichen wird mit der besten Regel des Modells (zeitabhängige **DP**). Alle Daten sind erfunden; ein Anwendungsbeispiel,
keine Beratung.

Weiter unten: fünf Experimente mit Verdikt, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/buchungen-durcheinander-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Wer begrenzte Plätze zu mehreren Preisen verkauft, hält oft einige für Kunden frei, die mehr zahlen. Buchen diese aber nicht erst am Ende, sondern zwischendurch, stellt sich eine Frage: Zählt man die **freien Plätze**, oder zählt man, wie viele **billige Buchungen** man schon angenommen hat? Beides benutzt dieselbe Zahl freigehaltener Plätze und kann verschieden entscheiden. Die Demo vergleicht beide Regeln mit einer genauen Rechnung, mit dem jeweils besten festen Wert und mit regelmäßigem Neurechnen, auch bei falscher Vorhersage. Keine der beiden Regeln ist in allen Fällen besser. Es ist ein vereinfachtes Modell mit erfundenen Zahlen.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/buchungen-durcheinander-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktionieren die zwei Lesarten", expanded=True):
    st.markdown(
        """
1. **Schutzniveau:** y₁ Plätze bleiben für Klasse 1 frei (gegen die Klassen 2 und 3), y₂ ≥ y₁ Plätze für die Klassen 1 und 2 (gegen Klasse 3). Hier rechnet sie die
   Regel **EMSR-b** einmal vor Buchungsbeginn aus der erwarteten Nachfrage und ihrer Streuung.
2. **Theft-Lesart:** Eine Anfrage der Klasse 2 (3) wird nur angenommen, wenn **mehr als y₁ (y₂) Plätze frei** sind. Schon verkaufte teure Buchungen zählen nicht: Der
   Platz bleibt geschützt, auch wenn die teure Buchung längst da ist.
3. **Buchungsgrenzen (Standard-Verschachtelung):** Aus den Klassen 2 und 3 zusammen werden höchstens **C − y₁** Buchungen angenommen, aus Klasse 3 höchstens **C − y₂**.
   Teure Buchungen füllen den für sie freigehaltenen Teil.
4. **Beispiel:** C = 2 Plätze, y = 1. Erst bucht Klasse 1, dann Klasse 2. Theft: ein Platz ist frei, nicht mehr als 1, also **abgelehnt**. Buchungsgrenze: aus Klasse 2 ist
   höchstens 1 erlaubt, bisher keine, also **angenommen**.
5. **Billig zuerst** gibt es noch keine teuren Buchungen, wenn die billigen kommen: Beide Lesarten entscheiden gleich. Bei **gemischter** Folge können sie verschieden entscheiden.
6. **Die Falle:** ein Schutzniveau berechnen und ohne Blick auf die Lesart als Theft-Regel einsetzen.
        """
    )
    st.markdown(
        """
| Regel im Vergleich | Was sie tut |
|---|---|
| **EMSR-b** (Expected Marginal Seat Revenue, Version b) | Fasst die teureren Klassen zu einer zusammen (Summe der Nachfrage, nachfragegewichteter Mittelpreis) und wendet Littlewoods Regel in der Normalnäherung an: Platz freihalten, solange die Chance, ihn teurer zu verkaufen, größer ist als das Preisverhältnis. |
| **gar kein Schutz** | Jede Anfrage annehmen, solange ein Platz frei ist (Niveaus 0 / 0). |
| **bestgewählt** | Je Lesart das feste Niveaupaar mit dem höchsten erwarteten Erlös auf der Prognose, für genau diese Aufgabe durch **Vollsuche** über alle Paare mit y₁ ≤ y₂ gesucht. |
| **je Periode neu** | EMSR-b in jeder Periode aus der Restnachfrage, auf die freien Plätze angewandt. Dann entscheiden beide Lesarten gleich. |
| **DP** (dynamische Programmierung) | Rechnet rückwärts den Wert jedes freien Platzes in jeder Periode und nimmt eine Anfrage an, wenn ihr Preis mindestens so hoch ist wie dieser Wert. In diesem Modell optimal. |
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Reihenfolge der Buchungen**")
    mischung = st.slider("Mischung", *bounds("mischung_slider"), step=C.MISCH_SCHRITT, key="mischung_slider",
                         help="0: jede Klasse bucht in einem eigenen Block (fällt eine Blockgrenze mitten in eine Periode, teilen sich dort zwei Klassen die Periode); 1: die Wahrscheinlichkeit jeder Klasse ist in allen Perioden dieselbe (höchstens eine Anfrage je Periode); dazwischen linear gemischt.")
    reihenfolge = st.radio("Reihenfolge der Blöcke", P.REIHENFOLGEN, key="reihenfolge_radio", horizontal=True,
                           help="Wirkt bei Mischung unter 1: welcher Block zuerst bucht.")
    st.markdown("**Abfahrt und Nachfrage**")
    kapazitaet = st.slider("Kapazität C (Slots)", *bounds("c_slider"), key="c_slider", help="Plätze der Abfahrt.")
    last = st.slider("Erwartete Nachfrage (% der Plätze)", *bounds("last_slider"), step=C.LAST_SCHRITT, key="last_slider",
                     help="Alle drei Klassen zusammen, im Verhältnis 20 : 30 : 50 (Klasse 1 : 2 : 3).")
    p2 = st.slider("Preis Klasse 2 (Klasse 1: 1000)", *bounds("p2_slider"), step=C.PREIS_SCHRITT, key="p2_slider")
    p3 = st.slider("Preis Klasse 3", *bounds("p3_slider"), step=C.PREIS_SCHRITT, key="p3_slider")
    st.markdown("**Prognose**")
    fehler = st.slider("Prognosefehler (%)", *bounds("fehler_slider"), step=C.FEHLER_SCHRITT, key="fehler_slider",
                       help="Alle Ankunftswahrscheinlichkeiten der Prognose um diesen Anteil zu niedrig (−) oder zu hoch (+). Bewertet wird auf der Wahrheit.")
    st.markdown("**Zufall**")
    seed = st.number_input("Zufalls-Seed der Buchungsfolge", *bounds("seed_input"), key="seed_input", step=1,
                           help="Wirkt nur auf die einzelne Buchungsfolge oben; alle Erwartungswerte sind exakt gerechnet.")
    st.button("🎲 Neue Buchungsfolge", width="stretch", on_click=randomize_seed)

sync_query_params({"mischung_slider": float(mischung), "reihenfolge_radio": reihenfolge, "c_slider": int(kapazitaet), "last_slider": float(last),
                   "p2_slider": int(p2), "p3_slider": int(p3), "fehler_slider": int(fehler), "seed_input": int(seed)})

s = E.Einstellung(float(mischung), reihenfolge, int(kapazitaet), float(last), int(p2), int(p3), int(fehler), int(seed))
a = _analyse(s)
w, aufg = a.werte, a.aufgabe

if s.fehler:
    st.info(f"Alle Regeln rechnen mit einer Prognose, die um {E.prognose_text(s.fehler)} ist. Bewertet wird auf der wahren Nachfrage; Bezug bleibt die DP mit richtiger Prognose.")

# --- Eine Buchungsfolge ------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Eine Buchungsfolge")
st.caption(
    f"{aufg.C} Slots, {aufg.T} Perioden, höchstens eine Anfrage je Periode; Preise {' / '.join(z(x, 0) for x in aufg.preise)}, erwartete Nachfrage "
    f"{' / '.join(z(x, 1) for x in aufg.nachfrage)}. EMSR-b-Niveaus (y₁ / y₂) vor Buchungsbeginn: **{niveaus(w.niveaus_emsr)}**. "
    "Ausgefüllt = angenommen, offen = abgelehnt; hinterlegte Perioden: die beiden Lesarten entscheiden verschieden."
)
st.plotly_chart(VIS.build_folge(a), width="stretch", key="folge_chart")
abweichend = a.abweichungen()
st.markdown(
    f"In dieser Folge entscheiden Theft und Buchungsgrenzen in **{len(abweichend)}** von {aufg.T} Perioden verschieden."
    if abweichend else "In dieser Folge entscheiden Theft und Buchungsgrenzen in jeder Periode gleich."
)
_tabelle([
    {"Regel": name, "Klasse 1": v.je_klasse[0], "Klasse 2": v.je_klasse[1], "Klasse 3": v.je_klasse[2], "Erlös dieser Folge": z(v.erloes, 0)}
    for name, v in (("Theft-Lesart", a.theft), ("Buchungsgrenzen", a.grenze), ("je Periode neu", a.neu), ("DP", a.dp))
])
st.caption("Eine einzelne Folge zeigt nur, wie die Regeln entscheiden; welche Regel besser ist, sagen die Erwartungswerte über alle Folgen:")

st.markdown("### Erwartungswerte (exakt gerechnet, alle Folgen)")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Theft: Verlust gegen DP", f"{z(w.verlust(w.emsr_theft), 2)} %")
unterschied = w.verlust(w.emsr_grenze) - w.verlust(w.emsr_theft)
m2.metric("Buchungsgrenzen: Verlust", f"{z(w.verlust(w.emsr_grenze), 2)} %", delta=f"{z(unterschied, 2)} Punkte gegen Theft",
          delta_color="inverse" if abs(unterschied) >= 0.005 else "off")
m3.metric("je Periode neu: Verlust", f"{z(w.verlust(w.neu_theft), 2)} %")
m4.metric("gar kein Schutz: Verlust", f"{z(w.verlust(w.kein), 2)} %")
dp_name = "DP mit richtiger Prognose" if not s.fehler else "DP-Politik der Prognose"
_tabelle([
    {"Regel": name, "Niveaus (y₁ / y₂)": niv, "erwarteter Erlös": z(wert, 0), "Verlust gegen DP (%)": z(w.verlust(wert), 2)}
    for name, niv, wert in (
        (dp_name, "je Zustand", w.dp_glaube),
        ("EMSR-b je Periode neu", "je Periode", w.neu_theft),
        ("bestgewählt, Theft", niveaus(w.paar_theft), w.abg_theft),
        ("bestgewählt, Buchungsgrenzen", niveaus(w.paar_grenze), w.abg_grenze),
        ("EMSR-b fest, Buchungsgrenzen", niveaus(w.niveaus_emsr), w.emsr_grenze),
        ("EMSR-b fest, Theft", niveaus(w.niveaus_emsr), w.emsr_theft),
        ("gar kein Schutz", "0 / 0", w.kein),
    )
])
st.caption(
    "Bestgewählt heißt: das beste Paar auf der Prognose, je Lesart durch Vollsuche für genau diese Aufgabe gesucht, bewertet auf der Wahrheit. Mit richtiger "
    "Prognose ist das der Bestfall fester verschachtelter Niveaus (y₁ ≤ y₂), in der Praxis so nicht zu haben. Neurechnen, Paarsuche und DP kennen alle dieselbe Buchungskurve. Bezugsgröße ist der erwartete Erlös der DP mit "
    f"richtiger Prognose ({z(w.optimum, 0)})."
)

st.markdown("---")

# --- Experiment 1 ------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Zwei Lesarten, eine Zahl")
st.caption(
    "Dieselben EMSR-b-Niveaus in beiden Lesarten über die ganze Mischung (je Mischung aus der dann gültigen Streuung gerechnet; die Zahlen stehen im Hover). "
    "Die gepunktete Linie ist Ihre Einstellung."
)
st.plotly_chart(VIS.build_mischung(_kurve(s), s.mischung), width="stretch", key="mischung_chart")
_verdikt(E.verdict_lesart(w.verlust(w.kein), w.verlust(w.emsr_theft), w.verlust(w.emsr_grenze), w.niveaus_emsr))
st.markdown(E.satz_raster_lesart(_tabellen()))

st.markdown("---")

# --- Experiment 2 ------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Erst das beste Paar suchen, dann urteilen")
st.caption(
    "Beide Lesarten bekommen ihr eigenes bestes festes Niveaupaar (Vollsuche über alle Paare mit y₁ ≤ y₂). Hier auf der wahren Nachfrage: Der Prognosefehler der Seitenleiste "
    "wirkt in diesem Experiment nicht. Mit der Fläche sehen Sie, wie empfindlich der Verlust auf das Paar reagiert."
)
f = _flaeche(s)
for key, vorgabe in (("e2_y1", f.emsr[0]), ("e2_y2", f.emsr[1])):
    st.session_state[key] = min(int(st.session_state.get(key, vorgabe)), s.C)


def _setze_paar(paar):
    st.session_state["e2_y1"], st.session_state["e2_y2"] = int(paar[0]), int(paar[1])


b1, b2, b3 = st.columns(3)
b1.button("Bestes Paar der Theft-Lesart", width="stretch", key="knopf_bestes_theft", on_click=_setze_paar, args=(f.paar_theft,))
b2.button("Bestes Paar der Buchungsgrenzen", width="stretch", key="knopf_bestes_grenze", on_click=_setze_paar, args=(f.paar_grenze,))
b3.button("EMSR-b-Paar", width="stretch", key="knopf_emsr", on_click=_setze_paar, args=(f.emsr,))
r1, r2 = st.columns(2)
y1 = r1.slider("von Hand: y₁", 0, s.C, key="e2_y1")
y2 = r2.slider("von Hand: y₂", 0, s.C, key="e2_y2")
hand = (y1, max(y1, y2))
if y2 < y1:
    st.caption(f"y₂ darf nicht unter y₁ liegen: Es gilt y₂ = y₁ = {y1}.")
h1, h2 = st.columns(2)
h1.metric(f"Theft mit {niveaus(hand)}: Verlust", f"{z(f.theft[hand], 2)} %")
h2.metric(f"Buchungsgrenzen mit {niveaus(hand)}: Verlust", f"{z(f.grenze[hand], 2)} %")
st.plotly_chart(VIS.build_flaeche(f, hand), width="stretch", key="flaeche_chart")
_verdikt(E.verdict_abstimmen(f.theft[f.paar_theft], f.grenze[f.paar_grenze], f.paar_theft, f.paar_grenze))
st.markdown(E.satz_raster_abstimmen(_tabellen()))

st.markdown("---")

# --- Experiment 3 ------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Wie oft neu rechnen?")
st.caption(
    "EMSR-b aus der Restnachfrage, auf die freien Plätze angewandt, an gleich weit verteilten Zeitpunkten. Die Buchungsgrenzen zählen ab dem letzten Rechnen. "
    "„Einmal“ ist die feste Regel; bei „je Periode“ sind beide Lesarten dieselbe Regel. Für zwei Klassen vergleicht auch die Demo revenue-management-demo eine "
    "je Zeitschritt neu gerechnete Littlewood-Regel mit der DP."
)
werte_neu = _neu(s)
stufe = st.select_slider("Zeitplan anzeigen für", options=list(werte_neu), format_func=VIS.NEU_LABEL.get, key="e3_stufe", value=4)
st.plotly_chart(VIS.build_neu(werte_neu, stufe), width="stretch", key="neu_chart")
_verdikt(E.verdict_neu(werte_neu))
st.markdown(E.satz_raster_neu(_tabellen()))
with st.expander(f"Zeitplan und Niveaus bei „{VIS.NEU_LABEL[stufe]}“"):
    _tabelle([{"Berechnung vor Periode": r["periode"] + 1, "y₁": r["niveaus"][0], "y₂": r["niveaus"][1]} for r in _zeitplan(s, stufe)])

st.markdown("---")

# --- Experiment 4 ------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Und wenn die Prognose falsch ist?")
st.caption(
    "Alle Regeln bekommen dieselbe falsche Prognose (alle Ankunftswahrscheinlichkeiten mal 1 + Fehler); die Buchungskurve, also die Verteilung über die "
    "Perioden, bleibt richtig. Das bestgewählte Paar wird auf der falschen Prognose gesucht. Verlust in % der DP mit richtiger Prognose; die Spalte Ihrer Einstellung ist mit ▶ markiert."
)
prog = _prognosen(s)
_tabelle([
    {"Regel": name, **{("▶ " if e == s.fehler else "") + (f"{e:+d} %" if e else "richtig"): z(prog[e][schluessel], 2) for e in prog}}
    for schluessel, name in E.REGEL_NAMEN.items()
])
_verdikt(E.verdict_prognose(s.fehler, prog[s.fehler]))
st.markdown(E.satz_raster_prognose(_tabellen()))

st.markdown("---")

# --- Experiment 5 ------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Gilt das auch anderswo?")
tab = _tabellen()
st.caption(
    f"{tab['raster1']['n']} Zufallsaufgaben (Zufalls-Seed {tab['raster1']['seed']}, vorgerechnet): C = 10 bis 25, erwartete Nachfrage 90 bis 200 % der Plätze, "
    "zwei untere Preise zwischen 200 und 900 (Klasse 1: 1000), zufällige Anteile der Klassen, drei Klassen, richtige Prognose. Die Regler oben wirken hier nicht."
)
c1, c2, c3 = st.columns(3)
stufen_name = c1.selectbox("Mischung", list(C.STUFEN_NAMEN), index=list(C.STUFEN_NAMEN).index(C.STUFE_STD), key="e5_stufe")
last_filter = c2.selectbox("Erwartete Nachfrage je Platz", list(C.LAST_FILTER), key="e5_last")
preis_filter = c3.selectbox("Preis Klasse 3 in % von Klasse 1", list(C.PREIS_FILTER), key="e5_preis")
zeilen = E.raster_auswahl(tab, C.STUFEN_NAMEN[stufen_name], last_filter, preis_filter)
if zeilen:
    st.plotly_chart(VIS.build_raster(zeilen), width="stretch", key="raster_chart")
    _tabelle([
        {"Regel": name, "Median (%)": z(k["median"], 2), "95-%-Quantil (%)": z(k["p95"], 2), "Aufgaben mit mehr als 1 % Verlust (%)": z(k["anteil_ueber1"], 0)}
        for schluessel, name, _ in VIS.RASTER_REGELN for k in (E.raster_kennzahlen(zeilen, schluessel),)
    ])
_verdikt(E.verdict_raster(*E.raster_zaehlungen(zeilen)))

st.markdown("---")

# --- Grenzen -----------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was gilt, wenn sie verletzt ist |
|---|---|
| **Buchungskurve bekannt** (wann welche Klasse bucht) | KURVE_SATZ |
| **Höchstens eine Anfrage je Periode, unabhängig über die Zeit** | Das legt die Streuung der Nachfrage fest. Deshalb schützt EMSR-b in der Basisaufgabe (20 Plätze, Preise 1000/600/300, Nachfrage 6/9/15) bei „billig zuerst“ 6 / 16, während die Demo schutzniveau-demo mit Poisson-Nachfrage derselben Mittel 5 / 16 rechnet. Stärker oder schwächer streuende Nachfrage ist hier nicht gemessen. |
| **EMSR-b nimmt unabhängige Klassen an** | Es addiert deren Varianzen. Wo sich im Modell Klassen eine Periode teilen, schließen sich ihre Anfragen aber aus, die Summe streut dann weniger als angesetzt. Wie sich die Niveaus damit ändern, ist nicht gemessen. |
| **Prognosefehler nur gemeinsam** | Experiment 4 skaliert alle Wahrscheinlichkeiten mit demselben Faktor. Fehler, die je Klasse verschieden sind, sind nicht gemessen. |
| **Drei Klassen, einzelne Plätze, keine Stornos, keine Gruppen, kein Netz** | Nicht gemessen. Im Modell weicht auch niemand auf eine andere (etwa teurere) Klasse aus, wenn seine geschlossen ist. |
| **Neurechnen zu gleich verteilten Zeitpunkten** | Andere Zeitpunkte sind nicht gemessen. |
| **Risikoneutral, eine Abfahrt** | Maßstab ist allein der erwartete Erlös je Abfahrt. |
""".replace("KURVE_SATZ", E.satz_kurve(_tabellen()))
)

st.markdown("---")

# --- Mathematik --------------------------------------------------------------------------------------------------------------------------------

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/buchungen-durcheinander-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind eine begrenzte Zahl von Plätzen, drei Preisklassen und je Periode die Wahrscheinlichkeit, mit der eine Anfrage jeder Klasse kommt; gesucht ist eine Annahmeregel mit hohem erwarteten Erlös.

| Symbol | Bedeutung |
|---|---|
| $C$ | Zahl der Plätze |
| $p_j$, $\lambda_j(t)$ | Preis der Klasse j (Klasse 1 ist die teuerste) und Wahrscheinlichkeit einer Anfrage in Periode t |
| $x$ | freie Plätze |
| $y_1 \le y_2$ | Schutzniveaus |
| $V_t(x)$ | erwarteter Erlös der besten Regel ab Periode t bei x freien Plätzen |
| $\Delta V_{t+1}(x)$ | Wert des x-ten Platzes in der Folgeperiode |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/buchungen-durcheinander-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben:** C Plätze; drei Klassen mit Preisen $p_1 \ge p_2 \ge p_3$; T Perioden; in Periode $t$ kommt mit Wahrscheinlichkeit $\lambda_j(t)$ eine Anfrage der Klasse $j$
(höchstens eine je Periode, $\sum_j \lambda_j(t) \le 1$), unabhängig über die Perioden. **Gesucht:** eine Annahmeregel mit hohem erwarteten Erlös.

| Symbol | Bedeutung |
|---|---|
| $x$ | freie Plätze |
| $y_1 \le y_2$ | Schutzniveaus |
| $V_t(x)$ | erwarteter Erlös der besten Regel ab Periode $t$ bei $x$ freien Plätzen |
| $\Delta V_{t+1}(x)$ | Wert des $x$-ten Platzes in der Folgeperiode, $V_{t+1}(x) - V_{t+1}(x-1)$ |
        """
    )
    st.markdown("**DP** (rückwärts, $V_{T+1} = 0$, $V_t(0) = 0$):")
    st.latex(r"V_t(x) = V_{t+1}(x) + \sum_{j=1}^{3} \lambda_j(t)\,\max\bigl(p_j - \Delta V_{t+1}(x),\, 0\bigr)")
    st.markdown("Angenommen wird eine Anfrage der Klasse $j$, wenn $p_j \\ge \\Delta V_{t+1}(x)$.")
    st.markdown("**Theft-Lesart:** Klasse $j+1$ annehmen, wenn $x > y_j$ (Klasse 1: wenn $x > 0$).")
    st.markdown(
        "**Buchungsgrenzen:** Mit den bisher verkauften Buchungen $s_2$ der Klassen 2 und 3 und $s_3$ der Klasse 3: Klasse 2 annehmen, wenn $x > 0$ und "
        "$s_2 < C - y_1$; Klasse 3, wenn außerdem $s_3 < C - y_2$."
    )
    st.markdown("**EMSR-b** (Nachfrage der Klassen 1 bis $j$ zusammen, Mittel $\\mu$, Streuung $\\sigma$, nachfragegewichteter Mittelpreis $\\bar p_j$):")
    st.latex(r"y_j = \mu + \sigma\,\Phi^{-1}\!\left(1 - \frac{p_{j+1}}{\bar p_j}\right),\qquad \bar p_j = \frac{\sum_{k\le j} p_k\,\mathbb{E}[D_k]}{\sum_{k\le j}\mathbb{E}[D_k]}")
    st.markdown(
        "Gerundet auf ganze Plätze (halbe aufwärts), auf 0 bis $C$ begrenzt und nicht fallend gemacht. Ist $p_{j+1} \\ge \\bar p_j$ oder gibt es keine Nachfrage, ist "
        "$y_j = 0$. Die Mittel und Varianzen sind Summen der Bernoulli-Ankünfte $\\lambda_j(t)$ der Restzeit ($\\lambda(1-\\lambda)$ je Periode).\n\n"
        "**Verlust** einer Regel mit erwartetem Erlös $R$:"
    )
    st.latex(r"\text{Verlust} = 100 \cdot \frac{V_1(C) - R}{V_1(C)}")
    st.markdown(
        """
**Was zugesagt ist:** Die DP ist in diesem Modell optimal (van Ryzin und Talluri 2005, Tutorial §2.4; nach dessen Anmerkungen zuerst von Lee und Hersh 1993 untersucht).
Ihre Regel darf sich mit der Zeit ändern. Feste Schutzniveaus sind nach den gelesenen Quellen optimal, wenn die Klassen nacheinander in getrennten Blöcken buchen:
billig zuerst (Tutorial §2.3) und nach Robinson (1995) auch in anderer Reihenfolge (Tutorial §2.3, Fußnote 6). Für gemischt buchende Klassen nennen die gelesenen
Quellen keine solche Zusage. McGill und van Ryzin (1999) berichten nach Robinson (1995), dass EMSR bei allgemeineren Nachfrageverteilungen beliebig schlechte
Ergebnisse liefern kann; eine Gütegarantie für EMSR-b steht in den gelesenen Quellen nicht. Das Tutorial berichtet nach Belobaba, dass EMSR-a und EMSR-b bei
gemischter Folge und häufigem Neurechnen gut abschneiden.

**Quellen:** G. van Ryzin, K. Talluri (2005), An Introduction to Revenue Management, INFORMS Tutorials in Operations Research. J. McGill, G. van Ryzin (1999),
Revenue management: research overview and prospects, Transportation Science 33(2), 233–256. Zitiert nach diesen beiden: T. C. Lee, M. Hersh (1993),
Transportation Science 27(3), 252–265; L. W. Robinson (1995), Operations Research 43(2), 252–263.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
