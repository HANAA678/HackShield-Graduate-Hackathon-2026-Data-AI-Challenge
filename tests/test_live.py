"""Dépôt en direct : les étapes arrivent dans l'ordre, et la décision est la même qu'avec le dépôt classique."""
import asyncio
import json
from backend import ingest
from backend.orchestrator import STEPS, process
from tests.test_api import api, PHOTO  # noqa: F401

FORM = {"policy_id": "POL-SYN-AUTO-001", "incident_date": "2026-11-17", "incident_type": "collision",
        "amount_eur": "1850", "description": "Choc sur le côté gauche en me garant"}


def events(response):
    return [json.loads(x[6:]) for x in response.text.split("\n\n") if x.startswith("data: ")]


def test_meme_decision_avec_ou_sans_ecran():
    claim, policy = ingest.load_official()[0]
    seen = []
    a = asyncio.run(process(claim, policy))
    b = asyncio.run(process(claim, policy, notify=seen.append))
    assert (a.decision.decision, a.decision.route, a.decision.citations) == (b.decision.decision, b.decision.route, b.decision.citations)
    done = [e["step"] for e in seen if e["type"] == "step" and e["state"] == "done"]
    assert done == list(STEPS)
    assert {e["agent"] for e in seen if e["type"] == "agent"} == {"form", "image", "pdf", "audio"}


def test_un_ecran_en_panne_ne_bloque_rien():
    claim, policy = ingest.load_official()[0]

    def broken(_):
        raise RuntimeError("écran fermé")
    assert asyncio.run(process(claim, policy, notify=broken)).decision.route == "automatic"


def test_flux_http(api):  # noqa: F811
    r = api.post("/claims/live", data=FORM, files=[("files", ("p.svg", PHOTO, "image/svg+xml"))])
    assert r.status_code == 201 and r.headers["content-type"].startswith("text/event-stream")
    ev = events(r)
    assert ev[0]["type"] == "start" and ev[-1]["type"] == "done"
    assert ev[-1]["claim_id"] == ev[0]["claim_id"]
    assert api.get("/claims/" + ev[-1]["claim_id"]).status_code == 200      # le dossier est bien enregistré


def test_flux_refuse_les_memes_erreurs(api):  # noqa: F811
    assert api.post("/claims/live", data={**FORM, "incident_date": "2099-01-01"}).status_code == 422
    assert api.post("/claims/live", data={**FORM, "amount_eur": "-5"}).status_code == 422
