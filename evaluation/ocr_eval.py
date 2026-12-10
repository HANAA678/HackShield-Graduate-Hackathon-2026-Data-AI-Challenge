"""Mesure l'OCR sur des PDF scannés simulés : python -m evaluation.ocr_eval

Chaque page est une IMAGE (aucun texte dans le PDF) : penchée, floutée ou bruitée. Ce ne sont pas
de vrais scans. Nécessite requirements-ia.txt."""
import json
import random
import tempfile
import time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from backend import ingest, ocr
from backend.agents import pdf
from backend.errors import AgentError

R = random.Random(7)
LEVELS = {"propre": (0, 0, 0), "penché": (1.8, .6, 4), "flou": (.5, 1.6, 6), "très dégradé": (3, 2.6, 14)}


def scan(path, text, tilt, blur, noise):
    im = Image.new("RGB", (1240, 1000), "#fbfaf6")
    d, font = ImageDraw.Draw(im), ImageFont.load_default(34)
    for i, l in enumerate(text.split("\n")):
        d.text((110, 120 + i * 78), l, font=font, fill="#222")
    if tilt:
        im = im.rotate(R.choice([-tilt, tilt]), fillcolor="#fbfaf6", resample=Image.BICUBIC)
    im = im.filter(ImageFilter.GaussianBlur(blur)) if blur else im
    if noise:
        a = np.asarray(im).astype(int) + np.random.default_rng(R.randrange(9999)).normal(0, noise, (1000, 1240, 1))
        im = Image.fromarray(a.clip(0, 255).astype("uint8"))
    im.save(path, "PDF", resolution=150)


def main(n=10):
    out, ms = {}, []
    with tempfile.TemporaryDirectory() as tmp:
        for level, spec in LEVELS.items():
            amount_ok = date_ok = wrong = refused = 0
            for i in range(n):
                value = R.randrange(300, 9000) + R.choice([0, .5])
                w, c = f"{int(value):,}".replace(",", " "), f"{round(value % 1 * 100):02d}"
                day = f"2026-{R.randrange(1, 13):02d}-{R.randrange(1, 28):02d}"
                f = Path(tmp) / f"{level}-{i}.pdf"
                scan(f, R.choice([f"GARAGE FICTIF\nDevis\nDate du devis : {day}\nMontant total TTC : {w},{c} EUR",
                                  f"Carrosserie\nDate : {day}\nTotal HT : {value / 1.2:.2f}\nTotal TTC : {w},{c} EUR"]), *spec)
                t = time.perf_counter()
                try:
                    a = pdf.run({"files": [str(f)]})[0].attributes
                    amount_ok += abs(a["amount_eur"] - value) < .01
                    wrong += abs(a["amount_eur"] - value) >= .01
                    date_ok += a.get("estimate_date") == day
                except AgentError:
                    refused += 1
                ms.append((time.perf_counter() - t) * 1000)
            out[level] = {"pdf": n, "montant_exact": amount_ok, "date_exacte": date_ok,
                          "montant_faux": wrong, "refuse": refused}
    ms.sort()
    result = {"niveaux": out, "latence_moyenne_ms": round(sum(ms) / len(ms)), "latence_p95_ms": round(ms[int(len(ms) * .95) - 1]),
              "limite": "Scans simulés, pas de vrais documents. Un montant lu par OCR doit coïncider avec le montant déclaré, sinon un humain confirme."}
    (ingest.ROOT / "results/ocr.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), "utf-8")
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    if not ocr.ready():
        raise SystemExit("Installez d'abord : pip install -r requirements-ia.txt")
    main()
