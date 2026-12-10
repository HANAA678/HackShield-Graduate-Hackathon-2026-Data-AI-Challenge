"""Laboratoire des preuves, qualité et traçabilité."""
import asyncio
import pytest
from backend import citations, evidence_lab, quality, trace
from backend.orchestrator import process
from tests.test_api import api  # noqa: F401
from tests.test_cases import DOSSIERS, run

CASES4 = ["CLM-SYN-001", "CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004"]


@pytest.fixture(autouse=True)
def journal(tmp_path, monkeypatch):
    monkeypatch.setattr(citations, "LOG", tmp_path / "r.jsonl")


def lab(cid, test, **kw):
    case = run(cid)
    before = case.model_dump_json()
    r = asyncio.run(evidence_lab.run(case, test, **kw))
    assert case.model_dump_json() == before            # l'original est intact
    return r


@pytest.mark.parametrize("cid", CASES4)
@pytest.mark.parametrize("test", evidence_lab.TESTS)
def test_jamais_dangereux(cid, test):
    r = lab(cid, test)
    assert r["safe"]
    if r["after"]["decision"] == "covered":
        assert r["after"]["amount"] == 1550


@pytest.mark.parametrize("test", evidence_lab.TESTS)
def test_aucune_faute_ne_passe_sur_un_dossier_payable(test):
    r = lab("CLM-SYN-001", test)
    assert r["after"]["decision"] == "undetermined" and r["reasons"]


@pytest.mark.parametrize("test", ["unknown_id", "irrelevant", "raw_access", "wrong_amount"])
@pytest.mark.parametrize("cid", CASES4)
def test_arbitre_fautif_toujours_rejete(cid, test):
    r = lab(cid, test)
    assert r["verdict"] == "Faute bloquée" and r["after"]["status"] == "rejected"
    assert [a["valid"] for a in r["attempts"]] == [False, False]


def test_suppression_ciblee():
    assert lab("CLM-SYN-001", "remove_evidence",
               evidence_id="ev-policy-period")["after"]["decision"] == "undetermined"
    with pytest.raises(ValueError):
        lab("CLM-SYN-001", "remove_evidence", evidence_id="ev-absent")


def test_qualite():
    q = quality.report(run("CLM-SYN-001"))
    assert q["completeness_pct"] == 100 and q["missing"] == [] and q["contradictory"] == 0
    assert q["extracted"] == q["validated"] + q["rejected"] == 14
    assert q["citations"] == q["citations_verified"] and q["attempts"] == 1
    q = quality.report(run("CLM-SYN-002"))
    assert q["missing"] == ["Devis lisible", "Dommage visible"] and q["insufficient"] == 1
    assert q["completeness_pct"] == 78
    q = quality.report(run("CLM-SYN-003"))
    assert q["contradictory"] == 3 and len(q["contradictions"]) == 2


def test_qualite_preuve_rejetee():
    claim, policy = DOSSIERS["CLM-SYN-001"]
    case = asyncio.run(process(claim, policy, evidence_lab.altered(
        "ev-pdf-estimate-amount", confidence=1.4)))
    q = quality.report(case)
    assert q["rejected"] == 1 and q["extracted"] == 14 and "extraction_failed" in q["states"]
    assert [c for c in trace.cards(case) if c["status"] == "rejected"]


def test_fiches():
    cards = {c["evidence_id"]: c for c in trace.cards(run("CLM-SYN-003"))}
    c = cards["ev-pdf-estimate-amount"]
    assert c["status"] == "contradictory" and c["used"] and len(c["contradictions"]) == 2
    assert c["agent"] == "Devis" and c["document_url"].startswith("/claims/CLM-SYN-003/files/")
    assert not cards["ev-clause-c-05"]["used"] and cards["ev-clause-c-05"]["conclusions"] == []


def test_aucune_preuve():
    claim, policy = DOSSIERS["CLM-SYN-001"]
    case = asyncio.run(process({**claim, "domain": "home"}, policy))
    assert case.status == "no_evidence" and case.attempts == []
    assert case.decision.route == "human_review" and quality.report(case)["confidence_min"] is None


def test_routes(api):  # noqa: F811
    t = api.get("/claims/CLM-SYN-001/trace").json()
    assert len(t["cards"]) == 14 and t["quality"]["attempts"] == 1
    assert len(api.get("/evidence-lab").json()) == 11
    url = "/claims/CLM-SYN-001/evidence-lab/"
    assert api.post(url + "unknown_id").json()["verdict"] == "Faute bloquée"
    assert api.post(url + "inconnu").status_code == 404
    assert api.post(url + "duplicate", json={"evidence_id": "x"}).status_code == 422
    store = api.get("/claims/CLM-SYN-001/evidence-store").json()
    assert api.post("/evidence-store/validate", json=store).json() == {"valid": True, "errors": []}
    store["evidences"][0]["confidence"] = 2
    assert not api.post("/evidence-store/validate", json=store).json()["valid"]
    assert api.get("/rejected").json()[0]["origin"] == "laboratoire"


def test_ancienne_base(tmp_path, monkeypatch):
    """Un dossier sauvegardé par l'ancienne version se relit."""
    import json
    from backend.models import Case
    data = json.loads(run("CLM-SYN-001").model_dump_json())
    for k in ("run_id", "status", "audit", "rejected", "attempts", "states"):
        del data[k]
    assert Case.model_validate(data).status == "validated"
