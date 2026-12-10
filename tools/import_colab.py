"""Import explicite des résultats de votre propre Colab (ne jamais charger un .pt/joblib inconnu).
Usage: python -m tools.import_colab chemin/vision_resultats.zip
       python -m tools.import_colab chemin/fraude_resultats.zip
"""
import argparse
import json
import shutil
import zipfile
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from backend.config import ROOT

ALLOWED = {"models/vision.pt", "models/vision_calibration.json", "results/vision_metrics.json",
           "models/fraude_tabulaire.joblib", "results/fraude_reelle.json", "results/rag_embeddings.json",
           "results/rag.json", "results/audio.json", "results/vision_intactes.json"}


def import_archive(path):
    with zipfile.ZipFile(path) as z, TemporaryDirectory() as temp:
        staged = Path(temp)
        names = set()
        for item in z.infolist():
            name = item.filename
            if item.is_dir():
                continue
            p = PurePosixPath(name)
            if p.is_absolute() or ".." in p.parts or "\\" in name or name in names:
                raise ValueError(f"Chemin ZIP refusé : {name}")
            if name not in ALLOWED and not (name.startswith(("results/vision/", "results/figures/")) and p.suffix in (".png", ".jpg", ".csv")):
                print("Ignoré :", name)          # par exemple demo_photos : jamais copié
                continue
            if item.file_size > 200_000_000:
                raise ValueError(f"Fichier trop volumineux : {name}")
            names.add(name)
            dest = staged / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(item) as src, dest.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            if p.suffix == ".json":
                json.loads(dest.read_text("utf-8"))
        if "models/vision.pt" in names and "results/vision_metrics.json" not in names:
            raise ValueError("Poids YOLO sans métriques Test")
        if "models/fraude_tabulaire.joblib" in names and "results/fraude_reelle.json" not in names:
            raise ValueError("Modèle fraude sans résultats")
        if not names:
            raise ValueError("Archive vide")
        for name in sorted(names):
            dest = ROOT / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(staged / name, dest)
        return sorted(names)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    a = p.parse_args()
    print("Importés :", *import_archive(a.archive), sep="\n")
