"""Les quatre cas officiels et le dossier exemple."""
import asyncio
import inspect
import json
import jsonschema
import pytest
from backend import ingest
from backend.agents import arbiter
from backend.citations import missing
from backend.orchestrator import process

EXPECTED = {e["claim_id"]: e for e in ingest.read_json(ingest.SYN / "expected-results.json")}
SCHEMA = ingest.read_json(ingest.ROOT / "contracts/evidence-store.schema.json")
DOSSIERS = {c["claim_id"]: (c, p) for c, p in ingest.load_official()}


def run(claim_id, **kw):
    claim, policy = DOSSIERS[claim_id]
    return asyncio.run(process(dict(claim), policy, **kw))


@pytest.mark.parametrize("claim_id", EXPECTED)
def test_resultat_officiel(claim_id):
    d, exp = run(claim_id).decision, EXPECTED[claim_id]
    assert d.decision == exp["coverage_decision"]
    assert d.route == exp["route"]
    assert set(exp["required_citations"]) <= set(d.citations)
    risk = ("unknown" if d.fraud_score is None else
            "high" if d.fraud_score >= .6 else "low")
    assert risk == exp["fraud_risk"]


@pytest.mark.parametrize("claim_id", DOSSIERS)
def test_schema_et_citations(claim_id):
    case = run(claim_id)
    jsonschema.validate(json.loads(case.store.model_dump_json()), SCHEMA)
    assert missing(case.decision, case.store) == []


def test_franchise():
    assert run("CLM-SYN-001").decision.eligible_amount_eur == 1550


def test_arbitre_aveugle():
    """Même décision avec un store seul, sans aucune pièce ni chemin de fichier."""
    case = run("CLM-SYN-001")
    assert list(inspect.signature(arbiter.run).parameters) == ["store"]
    assert arbiter.run(case.store) == case.decision
