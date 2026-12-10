import pytest
from fastapi.testclient import TestClient
from backend import citations, db, ingest, main, simulate


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "UPLOADS", tmp_path / "up")
    monkeypatch.setattr(db, "PATH", tmp_path / "t.db")
    monkeypatch.setattr(citations, "LOG", tmp_path / "rejected.jsonl")
    with TestClient(main.app) as c:
        yield c


DEVIS = (ingest.SAMPLE / "repair-estimate.txt").read_bytes()
PHOTO = (ingest.SAMPLE / "damage-left-side.svg").read_bytes()
FORM = {"policy_id": "POL-SYN-AUTO-001", "incident_date": "2026-11-17",
        "incident_type": "collision", "amount_eur": "1850"}


def depot(api, files=(), **kw):
    return api.post("/claims", data={**FORM, **kw}, files=[("files", f) for f in files])


def test_lecture(api):
    assert len(api.get("/claims").json()) == 5
    assert api.get("/claims/CLM-SYN-001/decision").json()["eligible_amount_eur"] == 1550
    assert api.get("/claims/INCONNU").status_code == 404
    assert {r["claim_id"] for r in api.get("/reviews").json()} == {
        "CLM-SYN-002", "CLM-SYN-003", "CLM-DEMO-001"}      # DEMO-001 : période du contrat absente


@pytest.mark.parametrize("n", ["SYN-001", "SYN-002", "SYN-003", "SYN-004", "DEMO-001"])
def test_tableau(api, n):
    b = api.get(f"/claims/CLM-{n}").json()["board"]["r"]
    ids = {t["id"] for t in b["tags"]}
    assert all(i in ids for p in b["phrases"] for i in p[1])     # chaque fil a ses deux bouts
    assert all(i in ids for p in b["pairs"] for i in p[:2])


def test_depot_et_refus(api):
    r = depot(api, [("../../x.txt", DEVIS)])
    assert r.status_code == 201
    case = api.get("/claims/" + r.json()["claim_id"]).json()
    assert case["decision"]["route"] == "human_review" and "files" not in case["claim"]
    assert depot(api, [("a.exe", b"x")]).status_code == 422
    assert depot(api, incident_date="hier").status_code == 422
    assert depot(api, incident_date="2026-02-31").status_code == 422


def test_photo_sans_modele(api):
    i = depot(api, [("a.jpg", b"x")]).json()["claim_id"]
    assert api.get(f"/claims/{i}/decision").json()["route"] == "human_review"
    assert api.get(f"/claims/{i}/files/0").content == b"x"
    assert api.get(f"/claims/{i}/files/9").status_code == 404


def test_hors_domaine(api):
    i = depot(api, domain="home").json()["claim_id"]
    b = api.get(f"/claims/{i}").json()["board"]
    assert b["r"]["tags"] == [] and b["r"]["route"] == "human_review"


def test_piece_ajoutee(api):
    i = depot(api).json()["claim_id"]
    assert api.get(f"/claims/{i}").json()["board"]["x"]["est"] is False
    api.post(f"/claims/{i}/documents", files=[("files", ("d.txt", DEVIS))])
    c = api.get(f"/claims/{i}").json()
    assert c["board"]["x"]["est"] is True and c["client_docs"] == 1


def test_revue(api):
    url, ev = "/claims/CLM-SYN-002/review", ["ev-form-amount"]
    ok = {"decision": "covered", "reason": "ok", "citations": ev, "amount_eur": 900}
    assert api.post(url, json={**ok, "citations": []}).status_code == 422
    assert api.post(url, json={**ok, "citations": ["ev-faux"]}).status_code == 422
    assert api.post(url, json={**ok, "amount_eur": None}).status_code == 422
    assert api.post(url, json={**ok, "reason": " "}).status_code == 422
    assert api.post(url, json=ok).status_code == 200
    assert "CLM-SYN-002" not in {r["claim_id"] for r in api.get("/reviews").json()}


def test_reexamen(api):
    api.post("/claims/CLM-SYN-004/contest")
    assert "CLM-SYN-004" in {r["claim_id"] for r in api.get("/reviews").json()}


def test_sauvegarde(api):
    i = depot(api, [("d.txt", DEVIS)]).json()["claim_id"]
    api.post("/claims/CLM-SYN-003/review", json={"decision": "escalate", "reason": "à vérifier"})
    with TestClient(main.app) as again:              # redémarrage du serveur
        assert again.get("/claims/CLM-SYN-003").json()["review"]["decision"] == "escalate"
        assert again.get(f"/claims/{i}").json()["board"]["x"]["est"] is True


def test_console(api):
    url = "/claims/CLM-SYN-001/simulate"
    go = lambda **k: api.post(url, json=k).json()
    assert go()["r"]["decision"] == "covered"
    assert go(amount_eur=9000)["r"]["route"] == "fraud_review"
    assert go(amount_eur=9000, incident_date="2026-11-25")["r"]["route"] == "fraud_review"
    assert go(estimate="none")["r"]["route"] == "human_review"
    assert go(photo="none")["r"]["route"] == "human_review"
    assert go(incident_type="mechanical_failure")["r"]["decision"] == "not_covered"
    assert go(attack="inject")["r"]["amount"] == 1550
    fake = go(attack="fake")
    assert fake["rejected"] and fake["r"]["decision"] == "covered"
    assert api.get("/rejected").json()[0]["state"] == "citation_invalid"
    assert api.get("/claims/CLM-SYN-001/decision").json()["decision"] == "covered"


@pytest.mark.parametrize("kind", ["missing", "date", "unread", "rate", "malf", "cite", "inj",
                                  "dom", "audio"])
def test_perturbations(api, kind):
    for n in ("SYN-001", "SYN-002", "SYN-003", "SYN-004"):
        assert api.post(f"/claims/CLM-{n}/perturb/{kind}").status_code == 200
    assert api.post(f"/claims/CLM-SYN-001/perturb/inconnu").status_code == 404


def test_assistant(api):
    ask = lambda q: api.post("/claims/CLM-SYN-001/chat", json={"question": q}).json()
    assert "1 550" in ask("Quel montant ?")["text"]
    assert ask("Quelle est la capitale ?")["citations"] == []
    assert api.get("/claims/CLM-SYN-001/similar").json()[0]["score"] > 0.5


def test_banc(api, monkeypatch):
    import asyncio
    r = asyncio.run(simulate.bench(80))
    assert len(r["routes"]) == 80 and r["broken"] == [0, 0, 0, 0]
