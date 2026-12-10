"""Fige les règles avant l'évaluation : python -m evaluation.freeze

Enregistre l'empreinte des fichiers de règles et de leurs seuils. run_eval signale ensuite
toute règle modifiée depuis : des chiffres obtenus après réglage ne seraient plus honnêtes."""
import json
from backend import evidence, ingest
from backend.agents import fraud

RULES = ["backend/agents/" + f for f in ("arbiter.py", "audit.py", "fraud.py", "contract.py",
                                         "form.py", "pdf.py", "image.py", "audio.py")]
RULES += ["backend/citations.py", "backend/evidence.py", "backend/orchestrator.py",
          "backend/ingest.py", "backend/reading.py", "backend/rag.py", "backend/ocr.py",
          "backend/lexical.py", "backend/semantic.py", "backend/vision.py", "backend/media.py",
          "backend/speech.py", "backend/models.py", "backend/quality.py"]
PATH = ingest.ROOT / "evaluation/frozen.json"


def current():
    # Fins de ligne normalisées : même empreinte sous Windows et Linux.
    return {f: evidence.sha256_data((ingest.ROOT / f).read_text(encoding="utf-8")) for f in RULES}


def changed():
    """Fichiers de règles modifiés depuis le gel (None si rien n'a été figé)."""
    if not PATH.exists():
        return None
    old = ingest.read_json(PATH)["files"]
    return [f for f, h in current().items() if old.get(f) != h]


if __name__ == "__main__":
    PATH.write_text(json.dumps({"frozen_at": evidence.now(), "fraud_threshold": fraud.THRESHOLD,
                                "fraud_ratio": fraud.RATIO, "files": current()}, indent=2),
                    encoding="utf-8")
    print("Règles figées.")
