"""Lit le fichier .env (jamais envoyé sur Git) et le met dans les variables d'environnement."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if (ROOT / ".env").exists():
    for line in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines():
        key, sep, value = line.partition("=")
        if sep and not key.lstrip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def get(name, default=""):
    return os.environ.get(name) or default
