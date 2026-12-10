"""Voix incertaine, journal, préparation du rendu."""
import json
import pytest
from backend import ingest, main, speech
from tests.test_api import api, depot, PHOTO  # noqa: F401
from tests.test_perturbations import go
from tools import rendre


@pytest.mark.parametrize("sure, route", [(.95, "automatic"), (.6, "automatic"), (.59, "human_review"), (.2, "human_review")])
def test_voix_incertaine(tmp_path, monkeypatch, sure, route):
    f = tmp_path / "voix.mp3"
    f.write_bytes(b"x")
    monkeypatch.setattr(speech, "ready", lambda: True)
    monkeypatch.setattr(speech, "transcribe", lambda p: ("J'ai eu un choc.", sure))
    files = ingest.load_official()[0][0]["files"]
    c = go({"files": [*files, str(f)]})
    assert c.decision.route == route
    assert all(x["valid"] for x in c.attempts)


def test_voix_non_lue(tmp_path):
    f = tmp_path / "voix.mp3"
    f.write_bytes(b"x")
    c = go({"files": [*ingest.load_official()[0][0]["files"], str(f)]})
    assert c.decision.route == "human_review"


def test_journal_sans_contenu(api):  # noqa: F811
    depot(api, [("p.svg", PHOTO)])
    api.post("/login", json={"name": "x", "password": "secret-123"})
    text = main.JOURNAL.read_text("utf-8")
    assert json.loads(text.splitlines()[0])["action"] == "POST /claims"
    assert "secret-123" not in text


def test_nom_de_branche():
    assert rendre.branch("Les Boss  AXA ") == "BRANCH_Les-Boss-AXA"


@pytest.mark.parametrize("path, ok", [(".env", False), ("comptes-demo.txt", False), ("vericlaim.db", False), ("uploads/a/b.jpg", False),
                                      ("demo_photos/a.jpg", False), ("backend/__pycache__/x.pyc", False), ("journal.jsonl", False),
                                      ("models/vision.pt", True), ("README.md", True), (".env.example", True), (".gitignore", True)])
def test_fichiers_a_ne_jamais_envoyer(path, ok):
    assert rendre.allowed(path) is ok
