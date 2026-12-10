"""Seuil pour payer sans humain, mesuré sur de vraies voitures intactes.

python -m tools.calibrer_intactes <intactes réglage> <abîmées réglage> <intactes test> <abîmées test>

Le seuil est choisi sur les photos de RÉGLAGE : le plus bas qui laisse au plus 2 % de fausses alertes.
Le TEST n'est regardé qu'une fois. Résultat : results/vision_intactes.json et models/vision_calibration.json."""
import json
import sys
from pathlib import Path
from backend import vision
from backend.errors import LowQuality
from backend.ingest import ROOT

sys.stdout.reconfigure(encoding="utf-8")
LIMIT = 0.02


def scores(folder):
    """(confiance maximale de chaque photo, nombre de photos refusées)"""
    out, refused = [], 0
    for f in sorted(Path(folder).rglob("*")):
        if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            try:
                found = vision.detect(f)
                out.append(found[0]["conf"] if found else 0.0)
            except LowQuality:
                refused += 1
    return out, refused


def rate(values, cut):
    return round(100 * sum(v >= cut for v in values) / len(values), 1) if values else None


def choose(intact, floor):
    """Plus petit seuil sûr. 1.01 : jamais de paiement sans humain sur une photo réelle."""
    grid = [x / 100 for x in range(round(100 * floor), 96, 5)]
    return next((t for t in grid if intact and sum(v >= t for v in intact) / len(intact) <= LIMIT), 1.01)


def main(a, b, c, d):
    if not vision.ready():
        raise SystemExit("Il faut models/vision.pt et ultralytics.")
    sure = vision.calibration()["sure"]
    (tune_ok, r1), (tune_hurt, r2), (ok, r3), (hurt, r4) = (scores(x) for x in (a, b, c, d))
    if len(tune_ok) < 50 or len(ok) < 50:
        raise SystemExit(f"Trop peu de photos intactes : {len(tune_ok)} et {len(ok)}.")
    pay = choose(tune_ok, sure)
    line = lambda t: {"seuil": t, "fausses_alertes_pct": rate(ok, t), "abimees_trouvees_pct": rate(hurt, t)}  # noqa: E731
    out = {"reglage": {"intactes": len(tune_ok), "abimees": len(tune_hurt)}, "test": {"intactes": len(ok), "abimees": len(hurt)},
           "refusees": r1 + r2 + r3 + r4, "montrer": line(sure), "payer": line(pay),
           "courbe": [line(x / 100) for x in range(25, 96, 5)]}
    (ROOT / "results/vision_intactes.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), "utf-8")
    cal = json.loads(vision.CALIBRATION.read_text("utf-8")) if vision.CALIBRATION.exists() else {}
    cal["auto"] = pay
    vision.CALIBRATION.write_text(json.dumps(cal, indent=2, ensure_ascii=False), "utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
