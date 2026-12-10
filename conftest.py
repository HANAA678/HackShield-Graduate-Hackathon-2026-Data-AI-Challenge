"""Réglages des tests : aucun vrai modèle d'IA n'est appelé."""
import pytest


@pytest.fixture(autouse=True)
def sans_ia(monkeypatch, tmp_path):
    monkeypatch.setenv("VERICLAIM_DEMO_SVG", "1")  # cas synthétiques uniquement
    from backend import auth, ocr, semantic, speech, vision
    monkeypatch.setattr(semantic, "downloaded", lambda name: False)
    monkeypatch.setattr(speech, "ready", lambda: False)
    from backend import main
    monkeypatch.setattr(main, "warm_up", lambda: None)
    monkeypatch.setattr(main, "JOURNAL", tmp_path / "journal.jsonl")
    monkeypatch.setattr(auth, "enabled", lambda: False)
    monkeypatch.setattr(ocr, "ready", lambda: False)
    monkeypatch.setattr(vision, "ready", lambda: False)
