"""Gemeinsame Fixtures: die Mini-Instanz des Handbeispiels (zwei Klassen und eine leere dritte, drei Perioden, zwei Plätze)."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Handbeispiel: C = 2, Preise 1000 und 400 (die dritte Klasse kommt nie), in jeder der drei Perioden Klasse 1 mit 0,3, Klasse 2 mit 0,5.
MINI_PREISE = (1000.0, 400.0, 200.0)
MINI_C = 2


def mini_profil(T: int = 3) -> np.ndarray:
    return np.tile(np.array([0.3, 0.5, 0.0]), (T, 1))


@pytest.fixture
def mini():
    return MINI_PREISE, mini_profil(), MINI_C
