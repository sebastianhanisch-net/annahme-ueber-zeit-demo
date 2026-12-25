"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets."""

# --- Regler ------------------------------------------------------------------------------------------------------------------------------------
MISCH_MIN, MISCH_MAX, MISCH_STD, MISCH_SCHRITT = 0.0, 1.0, 1.0, 0.05
C_MIN, C_MAX, C_STD = 5, 25, 20                       # Zustandsraum der Buchungsgrenzen (C+1)^3 je Periode; bei C = 25 höchstens 72 Perioden
LAST_MIN, LAST_MAX, LAST_STD, LAST_SCHRITT = 75.0, 200.0, 150.0, 12.5   # erwartete Nachfrage in % der Plätze
P2_MIN, P2_MAX, P2_STD, PREIS_SCHRITT = 500, 900, 600, 50
P3_MIN, P3_MAX, P3_STD = 100, 500, 300
FEHLER_MIN, FEHLER_MAX, FEHLER_STD, FEHLER_SCHRITT = -20, 20, 0, 10
SEED_MAX = 999999
SEED_STD = 3

KURVE_MISCHUNGEN = tuple(round(0.05 * i, 2) for i in range(21))

# --- Raster-Filter (Experiment 5); Grenzen: untere inklusive, obere ausgeschlossen --------------------------------------------------------------
STUFEN_NAMEN = {"billig zuerst (Blöcke)": "0", "Mischung 0,25": "0.25", "Mischung 0,5": "0.5", "gleichmäßig (Mischung 1)": "1", "teuer zuerst (Blöcke)": "teuer"}
STUFE_STD = "gleichmäßig (Mischung 1)"
LAST_FILTER = {"alle": (0.0, 99.0), "unter 1,3": (0.0, 1.3), "1,3 bis 1,6": (1.3, 1.6), "ab 1,6": (1.6, 99.0)}
PREIS_FILTER = {"alle": (0.0, 99.0), "unter 35 %": (0.0, 0.35), "35 bis 55 %": (0.35, 0.55), "ab 55 %": (0.55, 99.0)}

# --- Farben ------------------------------------------------------------------------------------------------------------------------------------
KLASSEN_NAMEN = ("Klasse 1 (teuer)", "Klasse 2", "Klasse 3 (billig)")
KLASSEN_FARBEN = ("#1f4e79", "#2F6B65", "#d9a441")
FARBE_THEFT, FARBE_GRENZE, FARBE_KEIN, FARBE_NEU, FARBE_DP = "#c7653a", "#2F6B65", "#999999", "#8e6c8a", "#1f4e79"
FARBE_OFFEN = "rgba(150,150,150,0.55)"
FARBE_ABWEICHUNG = "rgba(199,101,58,0.14)"

# --- Presets -----------------------------------------------------------------------------------------------------------------------------------


def _preset(**kw):
    basis = {"mischung": MISCH_STD, "reihenfolge": "billig zuerst", "C": C_STD, "last": LAST_STD, "p2": P2_STD, "p3": P3_STD, "fehler": 0,
             "seed": SEED_STD}
    basis.update(kw)
    return basis


PRESETS = {
    "Gleichmäßig": _preset(),
    "Halb gemischt": _preset(mischung=0.5),
    "Billig zuerst": _preset(mischung=0.0),
    "Wenig Last, gleichmäßig": _preset(last=112.5),
    "Teuer zuerst": _preset(mischung=0.0, reihenfolge="teuer zuerst"),
    "Prognose 20 % zu niedrig": _preset(fehler=-20),
}
PRESET_HELP = {
    "Gleichmäßig": "In jeder Periode kann jede der drei Klassen anfragen, mit zeitlich gleichbleibender Wahrscheinlichkeit (20 Plätze, Preise 1000/600/300, "
                   "Nachfrage 6/9/15). Dasselbe EMSR-b-Niveaupaar verliert in beiden Lesarten verschieden viel.",
    "Halb gemischt": "Halb Blöcke, halb gleichmäßig: der Unterschied der Lesarten ist kleiner als bei voller Mischung.",
    "Billig zuerst": "Die Klassen buchen in Blöcken, billig vor teuer (der Fall der Demo schutzniveau-demo). Beide Lesarten entscheiden gleich: kein Effekt. Der kleine Rest an Verlust kommt aus den zwei Perioden, in denen sich an einer Blockgrenze zwei Klassen die Periode teilen.",
    "Wenig Last, gleichmäßig": "Erwartete Nachfrage nur 112,5 % der Plätze: Hier verlieren beide Lesarten mehr als gar kein Schutz.",
    "Teuer zuerst": "Blöcke teuer vor billig: Alles annehmen ist optimal; die berechneten EMSR-b-Niveaus verlieren hier in beiden Lesarten Erlös.",
    "Prognose 20 % zu niedrig": "Alle Regeln rechnen mit 20 % zu niedrigen Ankunftswahrscheinlichkeiten; bewertet wird auf der Wahrheit.",
}
