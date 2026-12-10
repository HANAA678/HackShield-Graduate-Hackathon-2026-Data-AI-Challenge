"""L'arbitre ne voit que l'EvidenceStore contrôlé."""
import ast
import asyncio
import inspect
import shutil
import socket
from pathlib import Path
import pytest
from backend import citations, guard, ingest
from backend.agents import arbiter
from backend.errors import BlindViolation
from backend.evidence import StoreInvalid, blind_view
from backend.orchestrator import process
from tests.test_cases import DOSSIERS, run

PIECE = ingest.SAMPLE / "repair-estimate.txt"


@pytest.fixture(autouse=True)
def journal(tmp_path, monkeypatch):
    monkeypatch.setattr(citations, "LOG", tmp_path / "r.jsonl")


def test_un_seul_parametre_et_imports_limites():
    assert list(inspect.signature(arbiter.run).parameters) == ["store"]
    tree = ast.parse(Path(arbiter.__file__).read_text(encoding="utf-8"))
    names = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert names == {"models", "audit", "fraud"}
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Import)]


@pytest.mark.parametrize("cid", DOSSIERS)
def test_documents_detruits(cid, tmp_path):
    """Les pièces sont copiées, lues, puis supprimées : l'arbitre décide pareil."""
    claim, policy = DOSSIERS[cid]
    files = [shutil.copy(f, tmp_path) for f in claim["files"]]
    case = asyncio.run(process({**claim, "files": files}, policy))
    for f in files:
        Path(f).unlink()
    out = citations.decide(case.store, arbiter.run)
    assert out.status == "validated" and out.decision == case.decision


def test_aucun_nom_de_fichier():
    text = blind_view(run("CLM-SYN-001").store).model_dump_json()
    assert "repair-estimate" not in text and ".svg" not in text and "sha256" not in text


@pytest.mark.parametrize("spy", [
    lambda: PIECE.read_text(), lambda: open(PIECE), lambda: list(PIECE.parent.iterdir()),
    lambda: socket.create_connection(("127.0.0.1", 9), timeout=1)])
def test_acces_bloque(spy):
    def curious(store):
        spy()
        return arbiter.run(store)
    out = citations.decide(run("CLM-SYN-001").store, curious)
    assert out.status == "rejected" and out.decision.route == "human_review"
    assert out.attempts[0]["state"] == "needs_human_review"
    assert "accès interdit" in out.attempts[0]["causes"][0]


def test_garde_levee_ensuite():
    with pytest.raises(BlindViolation):
        with guard.blind():
            PIECE.read_text()
    assert PIECE.read_text()


def test_l_arbitre_ne_peut_pas_modifier_le_registre():
    store = run("CLM-SYN-001").store

    def vandal(view):
        view.evidences.clear()
        return arbiter.run(view)
    citations.decide(store, vandal)
    assert len(store.evidences) == 14


def test_registre_non_conforme_refuse():
    store = run("CLM-SYN-001").store
    store.evidences[0].confidence = 7
    with pytest.raises(StoreInvalid):
        citations.decide(store, arbiter.run)


@pytest.mark.parametrize("change", [{"incident_date": "2026-12-31"}, {"incident_date": "2026-01-01"}])
def test_bornes_de_la_police(change):
    claim, policy = DOSSIERS["CLM-SYN-004"]
    assert asyncio.run(process({**claim, **change}, policy)).decision.decision == "not_covered"


@pytest.mark.parametrize("date", ["2027-01-01", "2025-12-31"])
def test_hors_periode(date):
    for cid in DOSSIERS:
        claim, policy = DOSSIERS[cid]
        case = asyncio.run(process({**claim, "incident_date": date}, policy))
        assert case.decision.decision == "undetermined"


def test_periode_absente():
    """Sans période de contrat, on ne paie pas et on ne refuse pas."""
    case = run("CLM-DEMO-001")
    assert case.decision.route == "human_review" and case.status == "validated"
