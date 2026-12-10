"""Module backend/evidence.py : construction, contrôle et scellement."""
import json
import math
import pytest
from backend import evidence, ingest
from backend.evidence import EvidenceRegistry, EvidenceRejected, StoreInvalid, problems
from backend.models import Evidence
from tests.test_cases import DOSSIERS, run

SCHEMA_SHA = "c252d4614f893ea1b71175ae8aec88ee7716b9c899d1dab1c6a9e42198d6da10"
GOOD = {"evidence_id": "ev-form-amount", "source_type": "form", "source_ref": "claims.json#/0",
        "claim": "Montant déclaré : 10 EUR.", "confidence": 1, "attributes": {"amount_eur": 10}}


@pytest.fixture
def reg():
    return EvidenceRegistry("CLM-T", "run1")


def test_ajout_et_lecture(reg):
    reg.add(GOOD, "form")
    reg.add({**GOOD, "evidence_id": "ev-pdf-a", "source_type": "pdf"}, "pdf")
    assert reg.get("ev-form-amount").attributes == {"amount_eur": 10}
    assert [e.evidence_id for e in reg.by_source("pdf")] == ["ev-pdf-a"]
    assert reg.get("ev-absent") is None and len(reg) == 2
    assert reg.audit["ev-pdf-a"].agent == "pdf" and reg.audit["ev-pdf-a"].run_id == "run1"


@pytest.mark.parametrize("key", evidence.REQUIRED)
def test_champ_obligatoire(reg, key):
    with pytest.raises(EvidenceRejected, match=key):
        reg.add({k: v for k, v in GOOD.items() if k != key})


@pytest.mark.parametrize("change,word", [
    ({"confidence": 1.4}, "hors limites"), ({"confidence": -0.1}, "hors limites"),
    ({"confidence": math.nan}, "hors limites"), ({"confidence": math.inf}, "hors limites"),
    ({"confidence": "0.9"}, "non numérique"), ({"confidence": True}, "non numérique"),
    ({"evidence_id": "EV_1"}, "Identifiant invalide"), ({"evidence_id": "ev-é"}, "invalide"),
    ({"evidence_id": "ev-a\n"}, "invalide"), ({"source_type": "rumeur"}, "source inconnu"),
    ({"claim": "   "}, "claim"), ({"attributes": []}, "attributes"),
    ({"attributes": {"x": math.nan}}, "JSON"),
])
def test_preuve_mal_formee(reg, change, word):
    assert any(word in p for p in problems({**GOOD, **change}))
    reg.collect([{**GOOD, **change}], "form")
    assert len(reg) == 0 and reg.rejected[0].reasons and reg.rejected[0].agent == "form"


@pytest.mark.parametrize("raw", [None, [], "texte", 3])
def test_pas_un_objet(reg, raw):
    reg.collect([raw], "x")
    assert len(reg) == 0 and len(reg.rejected) == 1


def test_doublon_identique(reg):
    reg.collect([GOOD, GOOD], "form")
    assert len(reg) == 1 and "Doublon" in reg.rejected[0].reasons[0]


def test_doublon_different(reg):
    """On ne peut pas savoir laquelle est vraie : aucune n'est gardée, même plus tard."""
    reg.collect([GOOD, {**GOOD, "claim": "Autre."}, GOOD], "form")
    assert len(reg) == 0 and len(reg.rejected) == 3


def test_scellement_et_copie(reg):
    item = reg.add(GOOD, "form")
    store = reg.seal()
    item.attributes["amount_eur"] = 999
    assert store.get("ev-form-amount").attributes["amount_eur"] == 10


def test_scellement_refuse(reg):
    reg.items["x"] = Evidence.model_construct(**{**GOOD, "confidence": 3})
    with pytest.raises(StoreInvalid, match="confidence"):
        reg.seal()


def test_json_aller_retour(reg):
    reg.add(GOOD, "form")
    store = reg.seal()
    assert evidence.loads(evidence.dumps(store)) == store


@pytest.mark.parametrize("text", ["{", "[]", "{}", '{"claim_id": "x", "domain": "home"}'])
def test_json_refuse(text):
    with pytest.raises(StoreInvalid):
        evidence.loads(text)


def test_schema_officiel_inchange():
    """Notre copie du contrat est identique à celle du dépôt officiel."""
    assert evidence.sha256_file(evidence.SCHEMA) == SCHEMA_SHA


def test_exemple_officiel_accepte():
    path = ingest.SAMPLE / "expected-evidence-store.json"
    assert evidence.loads(path.read_text(encoding="utf-8")).claim_id == "CLM-DEMO-001"


@pytest.mark.parametrize("cid", DOSSIERS)
def test_tracabilite_des_dossiers(cid):
    case = run(cid)
    assert set(case.audit) == {e.evidence_id for e in case.store.evidences}
    for a in case.audit.values():
        assert a.agent and a.method and a.run_id == case.run_id and len(a.sha256) == 64
        assert a.zone is None               # aucune zone inventée : pas de modèle de vision
    # L'origine reste hors de l'EvidenceStore, qui garde le format officiel.
    data = json.loads(case.store.model_dump_json())
    assert evidence.schema_errors(data) == [] and "trace" not in data["evidences"][0]


def test_empreinte_du_document():
    case = run("CLM-SYN-001")
    a = case.audit["ev-pdf-estimate-amount"]
    assert a.sha256 == evidence.sha256_file(ingest.SAMPLE / "repair-estimate.txt")
    assert "1850" in a.excerpt and a.page is None        # un .txt n'a pas de page
