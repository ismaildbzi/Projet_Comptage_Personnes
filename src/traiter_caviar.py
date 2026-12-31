"""Relance les traitements CAVIAR depuis la racine du projet."""
from pathlib import Path
import json
from comptage import traiter

racine = Path(__file__).resolve().parents[1]
configs = json.loads((racine / "config_caviar.json").read_text(encoding="utf-8"))
for nom, config in configs.items():
    print(nom, flush=True)
    print(traiter(racine / "donnees/videos" / (nom + ".mp4"),
                  racine / "resultats" / nom, config), flush=True)
