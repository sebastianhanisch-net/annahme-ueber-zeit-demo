# Wenn Buchungen durcheinander kommen – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-annahme-ueber-zeit-demo.streamlit.app/)**

Teil der Reihe zu Revenue Management und Preisen für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die Demo schutzniveau-demo
behandelt Schutzniveaus unter der Annahme, dass die billigen Buchungen zuerst kommen. Hier fällt genau diese Annahme weg: Drei Buchungsklassen buchen
gemischt. Vehikel ist eine Abfahrt eines Containerschiffs mit C Slots. Alle Daten sind erfunden; ein Anwendungsbeispiel, keine Beratung.

## Kernfrage

Ein Schutzniveau hält Plätze für die teureren Klassen frei. Kommen die Klassen gemischt, lässt es sich auf zwei Arten anwenden:

* **Theft-Lesart:** Eine Anfrage der Klasse 2 (3) wird nur angenommen, wenn mehr als y₁ (y₂) Plätze **frei** sind. Schon verkaufte teure Buchungen zählen nicht.
* **Buchungsgrenzen (Standard-Verschachtelung):** Aus den Klassen 2 und 3 zusammen werden höchstens C − y₁ Buchungen angenommen, aus Klasse 3 höchstens C − y₂.

Wie viel Erlös kostet welche Lesart, was bringen das beste feste Paar und Neurechnen, und was bleibt davon bei falscher Prognose? Verlust heißt überall: erwarteter Erlös je
Abfahrt in Prozent unter der **zeitabhängigen DP desselben Ankunftsprozesses** (mit richtiger Prognose).

Die Basisaufgabe: C = 20 Plätze, Preise 1000 / 600 / 300, erwartete Nachfrage 6 / 9 / 15, 43 Perioden. Dasselbe EMSR-b-Niveaupaar (5 / 16) verliert bei
gleichmäßig gemischter Folge **12,2 %** in der Theft-Lesart und **5,7 %** als Buchungsgrenzen; je Periode neu gerechnet sind es **2,1 %**. Das ist keine Rangfolge
der Lesarten: Mit dem je Lesart für diese Aufgabe bestgewählten Paar liegt dort die Theft-Lesart vorn (4,5 gegen 5,4 %), und bei billig zuerst liegen alle Regeln mit Schutz bei 0,04 %. Diese 0,04 % kommen daher, dass bei 43 Perioden zwei Blockgrenzen mitten in einer
Periode liegen und sich dort zwei Klassen die Periode teilen; mit 50 oder 60 Perioden, bei denen beide Grenzen auf Periodengrenzen fallen, sind es 0,00 %.

## Modell

* C Plätze, drei Klassen mit Preisen p₁ ≥ p₂ ≥ p₃, T Perioden, je Periode höchstens eine Anfrage; Klasse j mit Wahrscheinlichkeit λ_j(t), unabhängig über die
  Perioden. Keine Stornos, keine Gruppen, kein Netz, kein Ausweichen auf eine andere Klasse.
* **Mischung** (Regler 0 bis 1): 0 = jede Klasse bucht in einem eigenen Block (billig zuerst oder teuer zuerst; fällt eine Blockgrenze mitten in eine
  Periode, teilen sich dort zwei Klassen die Periode anteilig, in der Basisaufgabe zweimal), 1 = die Wahrscheinlichkeit jeder Klasse ist in allen Perioden dieselbe
  (höchstens eine Anfrage je Periode); dazwischen linear gemischt. Die erwartete Nachfrage je Klasse bleibt dabei gleich.
* In der App ist T = ⌈max(erwartete Nachfrage, 1,5 · C) / 0,7⌉, die Nachfrage teilt sich im Verhältnis 20 : 30 : 50 auf die Klassen 1 : 2 : 3.
* **Prognosefehler:** Alle Regeln rechnen mit λ mal (1 + Fehler); bewertet wird auf der Wahrheit. In Experiment 2 und 5 der App wirkt der Fehler der Seitenleiste nicht.
* Formeln im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

| Regel | Was sie tut |
|---|---|
| DP (dynamische Programmierung) | Rückwärtsrechnung über (Periode, freie Plätze); annehmen, wenn der Preis mindestens dem Wert des Platzes entspricht. In diesem Modell optimal. |
| EMSR-b fest | Niveaus einmal vor Buchungsbeginn (Normalnäherung, Mittel und Varianz der Periodenankünfte), nicht fallend gemacht; in beiden Lesarten |
| bestgewählt | je Lesart das feste Niveaupaar mit dem höchsten erwarteten Erlös, durch Vollsuche über alle Paare mit y₁ ≤ y₂ |
| EMSR-b neu gerechnet | an 2, 4, 8 gleich weit verteilten Zeitpunkten oder je Periode, aus der Restnachfrage, auf die freien Plätze |
| gar kein Schutz | jede Anfrage annehmen, solange ein Platz frei ist |

„Bestgewählt“ wird für jede Aufgabe einzeln auf der Prognose gesucht, die bei richtiger Prognose die Wahrheit ist: Es ist dann der Bestfall fester verschachtelter
Niveaus (y₁ ≤ y₂), in der Praxis so nicht zu haben. Neurechnen, Paarsuche und DP kennen alle dieselbe Buchungskurve.

Alle Werte je Aufgabe sind **exakte Erwartungswerte** (keine Simulation). Die Buchungsgrenzen werden im Zustand (freie Plätze, Restkontingent der Klassen 2
und 3, Restkontingent der Klasse 3) gerechnet; eine Rückwärtsrechnung liefert damit den Wert aller Niveaupaare zugleich. Die einzelne Buchungsfolge in der App
(Zufalls-Seed, eigener Generator SplitMix64) dient nur der Anschauung. Je Periode neu gerechnet entscheiden beide Lesarten gleich.

EMSR-b stammt wörtlich aus schutzniveau-demo (`aaz_emsr.py`, Kopier-Test). Für zwei Klassen vergleicht auch die Demo revenue-management-demo eine je Zeitschritt
neu gerechnete Littlewood-Regel mit der DP.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen dieses Abschnitts rechnet `tests/test_claims.py` nach (Raster: aus `aaz_tabellen.json`, mit Stichprobe neu gerechnet). Verlust in %.

### Basisaufgabe über die Mischung

| Regel | Mischung 0 | 0,1 | 0,25 | 0,5 | 0,75 | 1 | teuer zuerst |
|---|---|---|---|---|---|---|---|
| gar kein Schutz | 38,23 | 36,05 | 32,80 | 27,36 | 21,86 | 16,35 | 0,00 |
| EMSR-b fest, Theft | 0,04 | 1,54 | 3,92 | 6,24 | 9,37 | 12,22 | 18,37 |
| EMSR-b fest, Buchungsgrenzen | 0,04 | 1,25 | 2,78 | 4,31 | 5,32 | 5,72 | 3,52 |
| bestgewählt, Theft | 0,04 | 1,24 | 2,54 | 3,88 | 4,51 | 4,52 | 0,00 |
| bestgewählt, Buchungsgrenzen | 0,04 | 1,18 | 2,59 | 4,29 | 5,17 | 5,40 | 0,00 |
| EMSR-b je Periode neu | 0,04 | 0,73 | 1,35 | 1,99 | 2,44 | 2,06 | 0,00 |

Bei Mischung 1 sind die EMSR-b-Niveaus 5 / 16 (bei Mischung 0: 6 / 16), das bestgewählte Theft-Paar ist 0 / 11, das bestgewählte Paar der Buchungsgrenzen 0 / 16.
Bei Mischung 0,1 ist die bestgewählte Buchungsgrenze minimal besser (1,18 gegen 1,24).

### Wie oft neu rechnen? (Basisaufgabe)

| Berechnungen | Mischung 0,5: Theft | Grenzen | Mischung 1: Theft | Grenzen |
|---|---|---|---|---|
| einmal | 6,24 | 4,31 | 12,22 | 5,72 |
| 2 | 4,76 | 3,39 | 7,21 | 4,79 |
| 4 | 3,46 | 2,81 | 3,10 | 3,21 |
| 8 | 2,64 | 2,36 | 2,93 | 3,35 |
| je Periode | 1,99 | 1,99 | 2,06 | 2,06 |

Bei Mischung 1 verlieren die Buchungsgrenzen mit 8 Berechnungen etwas mehr als mit 4 (3,35 gegen 3,21): Öfter ist nicht überall besser.

### Preise und Last (C = 20, 43 Perioden, Mischung 1)

| Preise, erwartete Nachfrage | kein Schutz | Theft | Grenzen | abg. Theft | abg. Grenzen | je Periode neu |
|---|---|---|---|---|---|---|
| 1000/600/300, 6/9/15 | 16,35 | 12,22 | 5,72 | 4,52 | 5,40 | 2,06 |
| 1000/750/500, 6/9/15 | 9,95 | 12,25 | 5,30 | 3,98 | 5,06 | 2,54 |
| 1000/600/300, 4,5/6,75/11,25 | 4,26 | 12,32 | 4,54 | 2,50 | 3,69 | 0,50 |
| 1000/750/500, 4,5/6,75/11,25 | 2,16 | 14,23 | 3,53 | 1,73 | 2,15 | 0,42 |

In den beiden Aufgaben mit weniger Nachfrage verlieren **auch die Buchungsgrenzen** mehr als gar kein Schutz.

### 600 Zufallsaufgaben, zwei Zufalls-Seeds

C = 10 bis 25, erwartete Nachfrage 90 bis 200 % der Plätze, zwei untere Preise gleichverteilt zwischen 200 und 900 (Klasse 1: 1000), Anteile der Klassen
Dirichlet(3, 3, 3), T = ⌈Nachfrage / 0,7⌉, richtige Prognose. **Mediane** aus Zufalls-Seed 8001, in Klammern die Gegenprobe 8002:

| Regel | billig zuerst | Mischung 0,25 | Mischung 0,5 | Mischung 1 | teuer zuerst |
|---|---|---|---|---|---|
| gar kein Schutz | 19,55 (17,50) | 16,93 (15,55) | 14,61 (13,35) | 9,29 (8,88) | 0,00 (0,00) |
| EMSR-b fest, Theft | 0,01 (0,01) | 2,42 (2,31) | 5,36 (5,00) | 11,18 (10,92) | 23,26 (22,53) |
| EMSR-b fest, Buchungsgrenzen | 0,01 (0,01) | 1,63 (1,57) | 2,72 (2,58) | 3,57 (3,38) | 1,88 (1,88) |
| bestgewählt, Theft | 0,00 (0,00) | 1,37 (1,29) | 2,20 (2,10) | 2,46 (2,34) | 0,00 (0,00) |
| bestgewählt, Buchungsgrenzen | 0,00 (0,00) | 1,58 (1,51) | 2,53 (2,42) | 2,92 (2,80) | 0,00 (0,00) |
| je Periode neu | 0,01 (0,01) | 0,40 (0,39) | 0,72 (0,65) | 0,84 (0,78) | 0,00 (0,00) |

Bei Mischung 1 (Zufalls-Seed 8001):

| Kennzahl | kein Schutz | Theft | Grenzen | abg. Theft | abg. Grenzen | je Periode neu |
|---|---|---|---|---|---|---|
| 95-%-Quantil | 25,70 | 15,45 | 6,56 | 5,00 | 6,03 | 2,63 |
| Aufgaben mit mehr als 1 % Verlust (von 600) | 526 | 595 | 570 | 502 | 511 | 253 |

Mit 2, 4 und 8 Berechnungen liegen die Mediane dort bei 4,78 / 2,09 / 1,12 % (Theft) und 2,35 / 1,60 / 1,24 % (Buchungsgrenzen).

Zählungen bei Mischung 1 (Zufalls-Seed 8001, in Klammern 8002):

* Die Theft-Lesart mit den EMSR-b-Niveaus ist in 335 (333) Aufgaben schlechter als gar kein Schutz, die Buchungsgrenze in 164 (151). In 581 (575) Aufgaben verliert Theft um
  mehr als 0,1 Punkte mehr als die Buchungsgrenze, umgekehrt in keiner (2).
* Mit dem bestgewählten Paar ist die Theft-Lesart in 424 (419) Aufgaben um mehr als 0,1 Punkte besser, die Buchungsgrenze in keiner. **Die Lesart ist kein Rang.** Bei Mischung 0,25
  ist dagegen die Buchungsgrenze in 69 (68) Aufgaben besser und die Theft-Lesart in 346 (350).
* Je Periode neu gerechnet liegt die Regel in 584 (578) Aufgaben vor dem besseren bestgewählten Paar (um mehr als 0,1 Punkte), in keiner dahinter.
* Unter 1, 2, 4 und 8 Berechnungen verliert ein selteneres Neurechnen in 13 (19) Aufgaben (Theft) bzw. 27 (24) Aufgaben (Buchungsgrenzen) um mehr als 0,1 Punkte weniger als ein häufigeres.
* **Billig zuerst:** Die festen EMSR-b-Niveaus haben in beiden Lesarten in jeder Aufgabe denselben Erwartungswert, je Periode neu gerechnet weicht in keiner Aufgabe um
  mehr als 0,1 Punkte davon ab; die bestgewählten Paare beider Lesarten tun es in je 42 (37) Aufgaben.
* **Teuer zuerst:** Gar kein Schutz ist in jeder der 600 Aufgaben optimal.

### Falsche Prognose

Basisaufgabe, alle Ankunftswahrscheinlichkeiten mit demselben Faktor falsch (die Buchungskurve bleibt richtig), Mischung 1:

| Regel | −20 % | −10 % | richtig | +10 % | +20 % |
|---|---|---|---|---|---|
| DP-Politik der Prognose | 1,46 | 0,29 | 0,00 | 0,24 | 0,88 |
| EMSR-b je Periode neu | 4,72 | 3,20 | 2,06 | 1,40 | 0,87 |
| bestgewählt, Theft | 9,64 | 5,38 | 4,52 | 5,44 | 7,61 |
| bestgewählt, Buchungsgrenzen | 9,87 | 6,50 | 5,40 | 5,91 | 8,59 |
| EMSR-b fest, Buchungsgrenzen | 8,11 | 7,00 | 5,72 | 6,50 | 9,11 |
| EMSR-b fest, Theft | 9,81 | 12,10 | 12,22 | 14,51 | 16,93 |

Bei Mischung 0 und 20 % zu hoher Prognose ist das bestgewählte Paar (4,26) schlechter als die EMSR-b-Niveaus (2,29): Das beste Paar einer falschen Prognose ist
keine Versicherung. Bei Mischung 0 und 20 % zu niedriger Prognose verlieren alle Regeln mit Schutz 5,43 % (DP-Politik der Prognose: 4,49 %).

600 Zufallsaufgaben, Mischung 1, Mediane (Zufalls-Seed 8001; die Gegenprobe 8002 weicht je Zelle um höchstens 0,24 Punkte ab):

| Regel | −20 % | −10 % | +10 % | +20 % |
|---|---|---|---|---|
| DP-Politik der Prognose | 0,71 | 0,17 | 0,18 | 0,78 |
| EMSR-b je Periode neu | 2,30 | 1,46 | 0,51 | 0,42 |
| bestgewählt, Theft | 4,86 | 3,21 | 2,98 | 4,68 |
| bestgewählt, Buchungsgrenzen | 5,26 | 3,55 | 3,56 | 5,13 |
| EMSR-b fest, Buchungsgrenzen | 4,59 | 3,57 | 4,48 | 5,98 |
| EMSR-b fest, Theft | 7,83 | 9,38 | 12,86 | 14,60 |

* Bei Mischung 1 liegt das Neurechnen bei allen vier Fehlern vor jeder der vier festen Regeln mit Niveaus: Der Median der Differenz je Aufgabe ist in beiden
  Rastern mindestens 1,3 Punkte.
* **Gegenfälle:** Bei Mischung 0,5 und 20 % zu niedriger Prognose verliert das Neurechnen in 324 von 600 Aufgaben um mehr als 0,1 Punkte mehr als die feste
  Theft-Lesart, bei Mischung 0,25 in 424 (bei 10 % zu niedrig: 214; Zufalls-Seed 8001). Bei billig zuerst ist der Median der Differenz zu den festen Buchungsgrenzen bei allen vier
  Fehlern 0,0 Punkte.
* Die DP-Politik derselben falschen Prognose ist bei Mischung 1 und −20 % in 517 (523) Aufgaben um mehr als 0,1 Punkte besser als das Neurechnen, bei +20 % in
  380 (354) Aufgaben schlechter.

### Falsche Buchungskurve (richtige Summen, falsche Mischung)

600 Zufallsaufgaben, billig zuerst gemischt, Mediane (Zufalls-Seed 8001, in Klammern die Gegenprobe 8002):

| wahre → geglaubte Mischung | DP-Politik | Theft fest | Grenzen fest | abg. Theft | abg. Grenzen | je Periode neu |
|---|---|---|---|---|---|---|
| 0 → 0,5 | 1,00 (0,94) | 0,04 (0,05) | 0,04 (0,05) | 1,80 (1,82) | 0,25 (0,26) | 3,36 (2,99) |
| 0,5 → 0 | 0,67 (0,60) | 5,81 (5,59) | 2,86 (2,66) | 5,70 (5,39) | 2,83 (2,66) | 1,54 (1,42) |
| 0,5 → 1 | 0,81 (0,78) | 5,20 (4,79) | 2,65 (2,58) | 3,43 (3,29) | 2,85 (2,77) | 3,86 (3,15) |
| 1 → 0,5 | 0,58 (0,50) | 11,40 (11,13) | 3,64 (3,40) | 4,36 (4,32) | 3,23 (3,13) | 0,79 (0,78) |

In zwei der vier gemessenen Fälle (0 → 0,5 und 0,5 → 1) liegt das Neurechnen in beiden Rastern **hinter** den festen Buchungsgrenzen.

### Größe der Abfahrt (Basisfamilie, Mischung 1)

| C | Perioden | kein Schutz | Theft | Grenzen | abg. Theft | abg. Grenzen | je Periode neu |
|---|---|---|---|---|---|---|---|
| 5 | 11 | 12,61 | 10,64 | 8,16 | 6,23 | 7,46 | 1,43 |
| 10 | 22 | 14,82 | 14,00 | 7,91 | 5,45 | 6,54 | 1,92 |
| 20 | 43 | 16,35 | 12,22 | 5,72 | 4,52 | 5,40 | 2,06 |
| 40 | 86 | 17,11 | 13,55 | 4,52 | 3,56 | 4,19 | 1,95 |
| 80 | 172 | 17,48 | 14,43 | 3,40 | 2,65 | 3,14 | 1,62 |

## Ehrliche Grenzen

* Höchstens eine Anfrage je Periode, unabhängig über die Zeit. Das legt die Streuung der Nachfrage fest: Deshalb schützt EMSR-b in der Basisaufgabe bei billig zuerst 6 / 16,
  während mit Poisson-Nachfrage derselben Mittel (wie in schutzniveau-demo) 5 / 16 herauskommt. Anders streuende Nachfrage ist nicht gemessen.
* EMSR-b rechnet mit unabhängigen Klassen und addiert deren Varianzen. Wo sich im Modell Klassen eine Periode teilen, schließen sich ihre Anfragen aber aus, die
  Summe der Klassen streut dann weniger als angesetzt. Wie sich Niveaus und Verluste mit der Varianz der Summe ändern, ist nicht gemessen.
* Prognosefehler nur gemeinsam für alle Klassen; Fehler je Klasse sind nicht gemessen. Falsche Buchungskurve: nur die vier Fälle oben, nur Mediane.
* Genau drei Klassen; keine Stornos, Gruppen oder Netze; kein Ausweichen auf eine andere Klasse.
* Neurechnen nur zu gleich weit verteilten Zeitpunkten.
* Maßstab ist allein der erwartete Erlös je Abfahrt (risikoneutral).
* Die Größenreihe endet bei C = 80; die Regler der App bei C = 25.

## Befunde und Korrekturen

Drei naheliegende Erwartungen, die die Messung nicht oder nur eingeschränkt stützt:

* **„Neurechnen bleibt auch bei falscher Prognose vor den festen Regeln.“** Im Raster gilt das nur bei Mischung 1. Bei Mischung 0,25 und 0,5 und 20 % zu niedriger
  Prognose ist die feste Theft-Lesart in mehr als der Hälfte der Aufgaben besser; bei billig zuerst bringt Neurechnen gegen die falsche Prognose im Median nichts.
* **„Das beste Paar ist mindestens so gut wie die berechneten Niveaus.“** Das ist nur bei richtiger Prognose sicher. Basisaufgabe, 20 % zu niedrige Prognose: die
  bestgewählten Buchungsgrenzen verlieren 9,87 %, die EMSR-b-Niveaus als Buchungsgrenzen 8,11 % (bei 20 % zu hoher Prognose dagegen 8,59 gegen 9,11 %).
* **„Neurechnen ist bei richtigen Nachfragesummen unbedenklich.“** Bei falscher Buchungskurve kann es hinter die festen Buchungsgrenzen fallen (Tabelle oben).

## Tests

`pytest tests/` – 215 Tests:

* **Orakel gegen die Definition** (`test_oracle_annahme.py`): beide Lesarten, alle Niveaupaare und das Neurechnen durch Aufzählung aller Anfragefolgen mit
  Zählen der Buchungen je Klasse (nicht über den Zustandsraum der Rechnung); DP gegen alle deterministischen Regeln einer Winzinstanz und gegen eine Stufen-DP
  im Blockfall.
* **Einheiten, Eigenschaften, Randfälle:** Handbeispiel (zwei Plätze, drei Perioden), Profil, Kontingente, Abschnitte, DP mindestens so gut wie jede Regel,
  Kapazität 0 und 1, Reglerränder.
* **Aussagen** (`test_claims.py`): die Zahlen dieser README und der App; Raster aus `aaz_tabellen.json`, Stichprobe der Zeilen neu gerechnet. Das ganze Raster
  rechnet `python tools/aaz_make_tables.py --check` neu (einige Minuten, nicht Teil von pytest).
* **Verdikte, Presets, Oberfläche:** jeder Zweig der Verdikte; jedes Preset zeigt, was sein Name sagt; AppTest für jeden Button, jeden Regler am Rand, jede
  Ansicht; Footer, Layout, Laufzeit-Importe, Kopien.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `aaz_profil.py` | Ankunftsprofil: Blöcke, Mischung, Prognosefehler |
| `aaz_dp.py` | zeitabhängige DP und Wert einer Politik |
| `aaz_regeln.py` | Theft, Buchungsgrenzen, Vollsuche, EMSR-b neu gerechnet |
| `aaz_emsr.py` | EMSR-a/-b und Littlewood (wörtliche Kopie aus schutzniveau-demo) |
| `aaz_welt.py` | Basisaufgabe, Varianten, Zufallsaufgaben |
| `aaz_werte.py` | alle Regeln an einer Aufgabe bewerten |
| `aaz_folge.py` | eine Buchungsfolge ziehen und nachspielen |
| `aaz_evaluation.py` | Auswertungen der App, Sätze aus dem Raster, Verdikte |
| `aaz_visualization.py` | Plotly-Abbildungen |
| `aaz_presets.py`, `aaz_constants.py` | Permalink, Presets, Reglergrenzen |
| `aaz_format.py`, `aaz_layout.py` | Zahlenformat, fester Kopf |
| `aaz_rng.py` | SplitMix64 (Portfolio-Vorlage) |
| `modul_frisch.py` | lädt Hilfsmodule nach einem Update neu |
| `aaz_tabellen.json` | eingefrorene Raster |
| `tools/aaz_make_tables.py` | Erzeuger der Raster mit den vorab festgelegten Kriterien |
| `tests/` | Tests (siehe oben) |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit, Test |
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Lauf |

## Bewusst nicht umgesetzt

* Mehr als drei Klassen, Gruppenanfragen, Stornos und Überbuchung, Netze, Ausweichen auf andere Klassen.
* Eine Fläche der Bid-Prices der DP.
* Optimierte Zeitpunkte des Neurechnens.

## Literatur

G. van Ryzin, K. Talluri (2005), An Introduction to Revenue Management, INFORMS Tutorials in Operations Research (gelesen: Abschnitt 2 und Teile von 3) – DP und
EMSR-b, Optimalität der DP in diesem Modell; das Tutorial berichtet nach Belobaba, dass EMSR-a und EMSR-b bei gemischter Folge und häufigem Neurechnen gut abschneiden.
J. McGill, G. van Ryzin (1999), Revenue management: research overview and prospects, Transportation Science 33(2), 233–256 (gelesen: Abschnitte 3 bis 6 und
Glossar) – die klassischen optimalen statischen Verfahren setzen unter anderem voraus, dass billig zuerst bucht; nach Robinson (1995) kann EMSR bei allgemeineren
Nachfrageverteilungen beliebig schlechte Ergebnisse liefern. Eine Gütegarantie für EMSR-b steht in den gelesenen Quellen nicht.
Zitiert nach diesen beiden Texten: L. W. Robinson (1995), Operations Research 43(2), 252–263 (optimale Schutzniveaus auch dann, wenn die nacheinander buchenden
Blöcke nicht nach Preis geordnet sind); T. C. Lee, M. Hersh (1993), Transportation Science 27(3), 252–265 (dynamisches Modell ohne feste Ankunftsreihenfolge).

## Lokal ausführen

Mit Python 3.14:

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Tests: `pip install -r requirements-dev.txt`, dann `pytest tests/`.

Repository: [github.com/sebastianhanisch-net/annahme-ueber-zeit-demo](https://github.com/sebastianhanisch-net/annahme-ueber-zeit-demo)

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
