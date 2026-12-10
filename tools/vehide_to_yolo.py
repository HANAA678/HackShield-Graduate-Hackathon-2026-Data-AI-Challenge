"""Convertit les annotations VehiDE en segmentation YOLO.
Usage : python tools/vehide_to_yolo.py annos.json dossier_images dossier_labels
Format supposé : {image: {"name", "regions": [{"all_x", "all_y", "class"}]}}. À VÉRIFIER."""
import json
import sys
from pathlib import Path
from PIL import Image

annos, images, labels = json.loads(Path(sys.argv[1]).read_text("utf-8")), *map(Path, sys.argv[2:4])
labels.mkdir(parents=True, exist_ok=True)
names_file = labels / "classes.txt"         # même ordre pour train et val
names = names_file.read_text("utf-8").split("\n") if names_file.exists() else []
for key, a in annos.items():
    src = images / a.get("name", key)
    if not src.exists():
        continue
    w, h = Image.open(src).size
    lines = []
    for r in a["regions"]:
        if r["class"] not in names:
            names.append(r["class"])
        pts = " ".join(f"{x / w:.5f} {y / h:.5f}" for x, y in zip(r["all_x"], r["all_y"]))
        lines.append(f"{names.index(r['class'])} {pts}")
    (labels / f"{src.stem}.txt").write_text("\n".join(lines), "utf-8")
names_file.write_text("\n".join(names), "utf-8")
print(names)
