"""Lecture des PDF scannés (sans texte), sur votre PC. Facultatif : requirements-ia.txt."""
import importlib.util
import re
from functools import lru_cache
from threading import Lock

MIN_SCORE = 0.75                # une ligne moins sûre est ignorée : le montant manquera, donc un humain
MAX_PAGES = 5
lock = Lock()


def ready():
    return all(importlib.util.find_spec(m) for m in ("rapidocr_onnxruntime", "pypdfium2"))


@lru_cache(maxsize=1)
def load():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()


# L'OCR colle souvent les mots : « MontanttotalTTC ». On ne répare que les libellés utiles.
WORDS = [r"(montant)(total)(ttc)", r"(montant)(total)(ht)", r"(montant)(ttc)", r"(montant)(ht)",
         r"(total)(ttc)", r"(total)(ht)", r"(total)([aà])(payer)", r"(net)([aà])(payer)",
         r"(sous-?total)(ttc)", r"(date)(du)(devis)", r"(devis)([ée]tabli|[ée]mis)(le)", r"(fait)(le)",
         r"(porti[eè]re|aile|pare-?chocs)(avant|arri[eè]re)(gauche|droite)",
         r"(porti[eè]re|aile|pare-?chocs)(avant|arri[eè]re|gauche|droite)"]


def repair(text):
    for w in WORDS:
        n = w.count("(")
        text = re.sub(w.replace(")(", r")[ \t]*("), " ".join(f"\\{i + 1}" for i in range(n)) + " ",
                      text, flags=re.I)
    return re.sub(r" {2,}", " ", text)


def lines(result):
    """Regroupe les morceaux d'une même ligne, de gauche à droite."""
    rows = []
    for box, text, score in sorted(result or [], key=lambda r: r[0][0][1]):
        if float(score) < MIN_SCORE:
            continue
        top, height = box[0][1], box[2][1] - box[0][1]
        if rows and abs(rows[-1]["top"] - top) < height * .6:
            rows[-1]["parts"].append((box[0][0], text))
        else:
            rows.append({"top": top, "parts": [(box[0][0], text)]})
    return repair("\n".join(" ".join(t for _, t in sorted(r["parts"])) for r in rows))


SCALES = (2.5, 2.0, 3.0)        # trois lectures à des tailles différentes, pour voter


def read_pages(path, scale=SCALES[0]):
    """Résultat gardé en mémoire : un même fichier n'est lu qu'une fois."""
    return list(_read(str(path), path.stat().st_mtime_ns, scale))


@lru_cache(maxsize=128)
def _read(path, _file_date, scale):
    import numpy as np
    import pypdfium2
    with lock:
        doc, out = pypdfium2.PdfDocument(path), []
        try:
            for n in range(min(len(doc), MAX_PAGES)):
                image = np.array(doc[n].render(scale=scale).to_pil().convert("RGB"))
                out.append(lines(load()(image)[0]))
        finally:
            doc.close()
    return tuple(out)
