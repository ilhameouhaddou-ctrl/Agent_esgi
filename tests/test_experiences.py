import importlib
from pathlib import Path

import pytest

from agent_esgi.reglages import Reglages

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
NOMS = sorted(fichier.stem for fichier in SCRIPTS.glob("exp_*.py"))


@pytest.mark.parametrize("nom", NOMS)
def test_chaque_variante_change_un_reglage(nom):
    experience = importlib.import_module(nom).EXPERIENCE
    assert nom == f"exp_{experience.nom}"
    for reglages in experience.variantes.values():
        assert reglages != Reglages()
