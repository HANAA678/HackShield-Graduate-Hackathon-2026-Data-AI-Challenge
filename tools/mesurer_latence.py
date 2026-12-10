"""Temps réel des modèles sur ce poste : python -m tools.mesurer_latence"""
import json
import math
import statistics
import sys
import time
from backend import ocr, speech, vision
from backend.ingest import AUDIO, ROOT

sys.stdout.reconfigure(encoding="utf-8")


def timed(files, work):
    start = time.perf_counter()
    work(files[0])
    cold_ms = (time.perf_counter() - start) * 1000
    ms = []
    for f in (files * 10)[:10]:
        t = time.perf_counter()
        work(f)
        ms.append((time.perf_counter() - t) * 1000)
    return {"mesures": len(ms), "moyenne_ms": round(statistics.mean(ms)), "p95_ms": round(sorted(ms)[math.ceil(.95*len(ms))-1]), "max_ms": round(max(ms)), "premier_appel_ms": round(cold_ms)}


def main():
    out = {}
    photos = sorted((ROOT / "demo_photos").glob("*.jpg"))
    scans = sorted((ROOT / "demo").glob("*scan*.pdf"))
    voices = [f for f in (ROOT / "demo_audio").glob("*") if f.suffix.lower() in AUDIO]
    if vision.ready() and photos:
        out["vision"] = timed(photos, lambda f: (vision._detect.cache_clear(), vision.detect(f)))
    if ocr.ready() and scans:
        out["ocr"] = timed(scans, lambda f: (ocr._read.cache_clear(), ocr.read_pages(f)))
    if speech.ready() and voices:
        out["audio"] = timed(voices, lambda f: (speech._transcribe.cache_clear(), speech.transcribe(f)))
    (ROOT / "results/latence.json").write_text(json.dumps(out, indent=2), "utf-8")
    print(out or "Aucun modèle installé, ou aucun fichier d'essai.")


if __name__ == "__main__":
    main()
