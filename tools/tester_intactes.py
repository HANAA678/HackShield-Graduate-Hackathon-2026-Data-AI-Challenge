"""Fausses alertes sur de vraies voitures intactes : python -m tools.tester_intactes

Mettez 20 photos ou plus de voitures SANS dommage dans photos_intactes/ (jamais sur Git)."""
import json
import sys
from backend import vision
from backend.errors import LowQuality
from backend.ingest import ROOT

sys.stdout.reconfigure(encoding="utf-8")


def main():
    folder = ROOT / "photos_intactes"
    files = [f for f in sorted(folder.glob("*")) if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
    if not vision.ready() or not files:
        raise SystemExit("Il faut models/vision.pt et des photos dans photos_intactes/.")
    alert = doubt = refused = 0
    for f in files:
        try:
            found = vision.detect(f)
        except LowQuality as e:
            refused += 1
            print(f"{f.name} : {e}")
            continue
        top = found[0]["conf"] if found else 0
        alert += top >= vision.SURE
        doubt += vision.DOUBT <= top < vision.SURE
        print(f"{f.name} : {'FAUSSE ALERTE, ' + found[0]['name'] if top >= vision.SURE else 'correct'} ({top:.2f})")
    out = {"photos": len(files), "fausses_alertes": alert, "doutes": doubt, "refusees": refused, "seuil": vision.SURE}
    (ROOT / "results/vision_intactes.json").write_text(json.dumps(out, indent=2), "utf-8")
    print(out)


if __name__ == "__main__":
    main()
