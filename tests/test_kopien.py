"""Kopierte Bausteine bleiben wörtlich: Vergleich mit der Quelle, solange sie im Portfolio-Ordner liegt, sonst ein gespeicherter Hash über den Quelltext.

`aaz_emsr.py` ist `schutzniveau-demo/snv_regeln.py` (Original der Linie, unverändert, es hat keine Importe aus anderen Demo-Modulen). `aaz_rng.py` ist die
Portfolio-Vorlage `tools/templates/rng_splitmix64_exact.py`. Eine Korrektur gehört in die Quelle und wird neu kopiert, nicht in die Kopie."""

import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KOPIEN = {
    "aaz_emsr.py": ("schutzniveau-demo/snv_regeln.py", "b5df71b53e86f643b42db3d73bb7f92e4e058db9b6c0fbc5e03ceedacd452b22"),
    "aaz_rng.py": ("sebastianhanisch-website/tools/templates/rng_splitmix64_exact.py", "d69b2b2fd67c1234cc0d79249676a662a2189d02803eea7d2edfb04b7a505a3f"),
}


def _text(pfad: Path) -> str:
    return pfad.read_text(encoding="utf-8").replace("\r\n", "\n")


@pytest.mark.parametrize("kopie", list(KOPIEN))
def test_kopie_hat_den_gespeicherten_stand(kopie):
    assert hashlib.sha256(_text(ROOT / kopie).encode("utf-8")).hexdigest() == KOPIEN[kopie][1]


@pytest.mark.parametrize("kopie", list(KOPIEN))
def test_kopie_stimmt_mit_der_quelle_ueberein_falls_vorhanden(kopie):
    quelle = ROOT.parent / KOPIEN[kopie][0]
    if not quelle.is_file():
        pytest.skip("Quelle liegt hier nicht")
    assert _text(ROOT / kopie) == _text(quelle), "die Kopie weicht von der Quelle ab: Änderungen gehören in die Quelle, danach neu kopieren"
