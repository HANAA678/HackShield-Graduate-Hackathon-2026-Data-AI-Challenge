"""Vérifie l'installation des quatre modèles : python -m tools.check_ia"""
import math
import struct
import sys
import tempfile
import wave
from pathlib import Path
from backend import ocr, semantic, speech, vision
from backend.errors import LowQuality

sys.stdout.reconfigure(encoding="utf-8")


def line(name, ok, text):
    print(f"[{'OK' if ok else '--'}] {name} : {text}")


def check_vision():
    if not vision.MODEL.exists():
        return False, "déposez vision.pt (notebook Colab) dans le dossier models"
    if not vision.ready():
        return False, "pip install -r requirements-ia.txt"
    from PIL import Image
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "test.jpg"
        Image.effect_noise((640, 480), 80).convert("RGB").save(f)
        vision.detect(f)
    return True, "le modèle répond"


def check_audio():
    if not speech.ready():
        return False, "pip install -r requirements-ia.txt"
    print("     Audio : premier lancement, téléchargement possible de plusieurs centaines de Mo...")
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "test.wav"
        with wave.open(str(f), "wb") as w:
            w.setparams((1, 2, 16000, 16000, "NONE", ""))
            w.writeframes(b"".join(struct.pack("<h", int(3000 * math.sin(i / 9)))
                                   for i in range(16000)))
        try:
            speech.transcribe(f)
        except LowQuality:
            pass                                    # un simple son : rien à transcrire, normal
    return True, "Whisper répond"


def check_ocr():
    if not ocr.ready():
        return False, "pip install -r requirements-ia.txt"
    ocr.load()
    return True, "RapidOCR répond"


def check_semantic():
    if not semantic.ready(semantic.DEFAULT):
        return False, "pip install -r requirements-ia.txt"
    semantic.encode(semantic.DEFAULT, "essai")      # premier lancement : télécharge le modèle
    return True, "MiniLM répond, il servira d'office"


for name, check in (("Photos", check_vision), ("Audio", check_audio), ("PDF scannés", check_ocr), ("Clauses", check_semantic)):
    try:
        line(name, *check())
    except Exception as e:
        line(name, False, f"{type(e).__name__} : {e}")
