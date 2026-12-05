"""Verdikte an von Hand gesetzten Werten: jeder Zweig, jede Schwelle (0,1 Punkte) und jede Zahl im Text."""

import aaz_evaluation as E


# --- Experiment 1 ------------------------------------------------------------------------------------------------------------------------------

def test_lesart_theft_teurer_und_mehr_als_kein_schutz():
    art, text = E.verdict_lesart(10.0, 12.2, 5.7, (5, 16))
    assert art == "warning"
    assert "Dasselbe Niveaupaar (5 / 16) kostet in der Theft-Lesart 12,2 %, als Buchungsgrenze 5,7 %." in text
    assert "In der Theft-Lesart ist das mehr als gar nicht zu schützen (10,0 %)." in text


def test_lesart_beide_mehr_als_kein_schutz_und_nur_grenzen():
    assert "Beide Lesarten verlieren damit mehr als gar kein Schutz (4,3 %)." in E.verdict_lesart(4.26, 12.3, 4.54, (4, 12))[1]
    assert "Als Buchungsgrenze ist das mehr als gar nicht zu schützen (1,0 %)." in E.verdict_lesart(1.0, 0.5, 2.0, (4, 12))[1]
    assert "mehr als" not in E.verdict_lesart(16.3, 12.2, 5.7, (5, 16))[1]


def test_lesart_gleich_unter_der_schwelle_und_theft_besser():
    art, text = E.verdict_lesart(38.2, 0.04, 0.041, (6, 16))
    assert art == "info" and "Hier ist die Lesart egal" in text and "6 / 16" in text and "mehr als" not in text
    assert "in der Theft-Lesart 0,04 %, als Buchungsgrenze 0,04 %" in text          # zwei Stellen: 0,04 darf nicht als 0,0 erscheinen
    assert "Hier ist die Lesart egal" in E.verdict_lesart(38.0, 2.0, 2.09, (1, 2))[1]
    art, text = E.verdict_lesart(38.0, 2.0, 2.2, (1, 2))
    assert art == "info" and "Theft-Lesart besser: 2,0 gegen 2,2 %" in text


def test_lesart_kleine_verluste_erscheinen_nicht_als_null():
    assert "Theft-Lesart besser: 0,04 gegen 0,2 %" in E.verdict_lesart(38.0, 0.04, 0.2, (1, 2))[1]
    assert "kostet in der Theft-Lesart 0,2 %, als Buchungsgrenze 0,04 %" in E.verdict_lesart(38.0, 0.2, 0.04, (1, 2))[1]


def test_lesart_ohne_schutz():
    art, text = E.verdict_lesart(0.5, 0.5, 0.5, (0, 0))
    assert art == "info" and "schützt hier nichts (Niveaus 0 / 0)" in text and "0,5 % Verlust" in text


# --- Experiment 2 ------------------------------------------------------------------------------------------------------------------------------

def test_abstimmen_besser_gleich_und_null():
    art, text = E.verdict_abstimmen(4.52, 5.40, (0, 11), (0, 16))
    assert art == "success" and "Bestes festes Paar, für diese Aufgabe gesucht: Theft 4,52 % (Niveaus 0 / 11), Buchungsgrenzen 5,40 % (Niveaus 0 / 16)" in text
    assert "Besser ist hier die Theft-Lesart." in text and "4,52 % hinter der DP" in text
    assert "Besser ist hier die Buchungsgrenze." in E.verdict_abstimmen(2.63, 2.48, (1, 5), (3, 10))[1]
    art, text = E.verdict_abstimmen(2.55, 2.59, (1, 16), (5, 16))
    assert art == "info" and "beide gleich gut" in text and "2,55 % hinter der DP" in text
    art, text = E.verdict_abstimmen(0.04, 0.04, (6, 16), (6, 16))
    assert "kommt hier auf weniger als 0,1 % an die DP heran" in text


# --- Experiment 3 ------------------------------------------------------------------------------------------------------------------------------

def test_neu_ohne_wirkung():
    art, text = E.verdict_neu({k: (0.041, 0.041) for k in (1, 2, 4, 8, 0)})
    assert art == "info" and "Neurechnen bringt hier nichts" in text and "0,04 %" in text


def test_neu_mit_rueckschritt():
    werte = {1: (12.22, 5.72), 2: (7.22, 4.79), 4: (3.10, 3.21), 8: (2.93, 3.35), 0: (2.06, 2.06)}
    art, text = E.verdict_neu(werte)
    assert art == "success"
    assert "Je Periode neu gerechnet verliert die Regel 2,06 %, einmal gerechnet 12,22 % (Theft) bzw. 5,72 % (Buchungsgrenzen)." in text
    assert "Nicht jedes zusätzliche Neurechnen hilft: als Buchungsgrenzen verliert 4-mal gerechnet 3,21 %, 8-mal gerechnet 3,35 %." in text


def test_neu_monoton_ohne_zusatz_und_schlechter():
    werte = {1: (6.0, 4.0), 2: (4.0, 3.0), 4: (3.0, 2.5), 8: (2.5, 2.3), 0: (2.0, 2.0)}
    assert "Nicht jedes" not in E.verdict_neu(werte)[1]
    schlecht = {1: (1.0, 1.0), 2: (1.5, 1.5), 4: (2.0, 2.0), 8: (2.5, 2.5), 0: (3.0, 3.0)}
    art, text = E.verdict_neu(schlecht)
    assert art == "warning" and "Nicht jedes" in text
    assert E.verdict_neu({1: (5.0, 2.0), 2: (4.0, 2.0), 4: (3.0, 2.0), 8: (3.0, 2.0), 0: (3.0, 3.0)})[0] == "info"


# --- Experiment 4 ------------------------------------------------------------------------------------------------------------------------------

def _v(**kw):
    basis = {"dp_glaube": 1.46, "neu": 4.72, "abg_theft": 9.64, "abg_grenze": 9.86, "emsr_grenze": 8.11, "emsr_theft": 9.81, "kein": 16.35}
    basis.update(kw)
    return basis


def test_prognose_neu_vorn_und_dp_besser():
    art, text = E.verdict_prognose(-20, _v())
    assert art == "success" and "20 % zu niedrig" in text and "das Neurechnen vorn (4,72 %)" in text
    assert "DP-Politik derselben Prognose ist besser als das Neurechnen (1,46 %)" in text


def test_prognose_andere_vorn_gleichauf_und_neu_besser_als_dp():
    art, text = E.verdict_prognose(20, _v(neu=9.0, abg_theft=7.6, dp_glaube=9.5))
    assert art == "warning" and "20 % zu hoch" in text and "liegt das bestgewählte Theft-Paar vorn (7,60 %), das Neurechnen bei 9,00 %" in text
    assert "Das Neurechnen ist hier besser als die DP-Politik derselben Prognose (9,50 %)" in text
    art, text = E.verdict_prognose(-10, _v(neu=2.0, emsr_grenze=2.05, dp_glaube=2.05))
    assert "gleichauf mit: EMSR-b fest als Buchungsgrenzen." in text and "liegt gleichauf (2,05 %)" in text
    art, text = E.verdict_prognose(10, _v(neu=9.0, abg_theft=7.6, emsr_grenze=7.62))
    assert "liegen das bestgewählte Theft-Paar und EMSR-b fest als Buchungsgrenzen vorn (7,60 %)" in text
    assert "liegen das bestgewählte Theft-Paar, EMSR-b fest als Buchungsgrenzen und gar kein Schutz vorn" in E.verdict_prognose(
        10, _v(neu=9.0, abg_theft=7.6, emsr_grenze=7.62, kein=7.65))[1]


def test_prognose_richtig_verweist_auf_die_experimente():
    art, text = E.verdict_prognose(0, _v(neu=2.06, dp_glaube=0.0))
    assert art == "info" and "Experimenten 1 bis 3" in text and "2,06 %" in text


# --- Experiment 5 ------------------------------------------------------------------------------------------------------------------------------

def test_raster_zaehlung():
    art, text = E.verdict_raster(600, 340, 160)
    assert art == "warning" and "In 340 von 600 Aufgaben dieser Auswahl" in text and "als Buchungsgrenzen: in 160 von 600 Aufgaben." in text
    art, text = E.verdict_raster(40, 0, 0)
    assert art == "success" and "In keiner der 40 Aufgaben" in text and "in keiner Aufgabe." in text
    assert E.verdict_raster(0, 0, 0) == ("info", "Keine Aufgabe in dieser Auswahl.")
    assert "In keiner der 7 Aufgaben" in E.verdict_raster(7, 0, 2)[1] and "in 2 von 7 Aufgaben." in E.verdict_raster(7, 0, 2)[1]
