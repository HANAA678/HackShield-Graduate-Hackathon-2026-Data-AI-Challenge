"""Contrôle des décisions à trois niveaux."""
import pytest
from backend import citations
from backend.citations import verify
from tests.test_cases import DOSSIERS, run


@pytest.fixture(autouse=True)
def journal(tmp_path, monkeypatch):
    monkeypatch.setattr(citations, "LOG", tmp_path / "r.jsonl")
    return tmp_path / "r.jsonl"


def broken(cid, **change):
    """Décision réelle, puis faussée. Retourne le verdict."""
    case = run(cid)
    data = case.decision.model_dump()
    for k, v in change.items():
        data[k] = v(data[k]) if callable(v) else v
    return verify(data, case.store)[1]


def add(*c):
    return lambda old: old + list(c)


def drop(*c):
    return lambda old: [x for x in old if x not in c]


def levels(v):
    return {c.level for c in v.checks if not c.ok}


@pytest.mark.parametrize("cid", DOSSIERS)
def test_decisions_reelles_valides(cid):
    case = run(cid)
    assert verify(case.decision, case.store)[1].valid and case.status == "validated"
    assert {c["level"] for c in case.attempts[-1]["checks"]} == {1, 2, 3}


# ----- Niveau 1 -----

@pytest.mark.parametrize("change", [
    {"confidence": 2}, {"decision": "peut-être"}, {"claim_id": "CLM-AUTRE"}, {"explanation": " "},
    {"needs_human_review": True}, {"route": "human_review", "needs_human_review": True},
    {"eligible_amount_eur": None}, {"eligible_amount_eur": -5}, {"fraud_score": 0.5},
    {"citations": lambda c: c + c[:1]},
])
def test_structure(change):
    v = broken("CLM-SYN-001", **change)
    assert not v.valid and levels(v) == {1} and v.causes


@pytest.mark.parametrize("raw", [None, "texte", [], {}, {"oops": 1}])
def test_sortie_informe(raw):
    d, v = verify(raw, run("CLM-SYN-001").store)
    assert d is None and v.state == "extraction_failed"


# ----- Niveau 2 -----

@pytest.mark.parametrize("bad", ["ev-invented", "C-99", "C-1", "CLM-SYN-002:ev-form-amount",
                                 "ev-clause-c-99", "", "EV-FORM-AMOUNT"])
def test_reference_inexistante(bad):
    v = broken("CLM-SYN-001", citations=add(bad))
    assert not v.valid and v.state == "citation_invalid" and bad in v.unknown


def test_preuve_d_un_autre_dossier():
    """ev-policy-scope existe pour SYN-004, pas pour SYN-001."""
    assert broken("CLM-SYN-001", citations=add("ev-policy-scope")).unknown == ["ev-policy-scope"]


def test_fausse_clause():
    """Une preuve nommée comme une clause, mais qui ne vient pas du contrat."""
    case = run("CLM-SYN-001")
    case.store.get("ev-clause-c-01").source_type = "form"
    assert "C-01" in citations.missing(case.decision, case.store)


def test_sans_preuve():
    assert 2 in levels(broken("CLM-SYN-001", citations=["C-01"]))


# ----- Niveau 3 -----

@pytest.mark.parametrize("cite", ["ev-form-incident-date", "ev-pdf-estimate-amount", "C-01", "C-05",
                                  "ev-policy-period", "ev-policy-deductible",
                                  "ev-policy-collision-coverage", "ev-image-left-side-damage"])
def test_couverture_mal_justifiee(cite):
    v = broken("CLM-SYN-001", citations=drop(cite))
    assert not v.valid and levels(v) == {3}


@pytest.mark.parametrize("amount", [1850, 1549, 1551, 2050, 0])
def test_calcul_faux(amount):
    v = broken("CLM-SYN-001", eligible_amount_eur=amount)
    assert any("calcul" in c for c in v.causes)


@pytest.mark.parametrize("cid,cite", [
    ("CLM-SYN-001", "ev-clause-c-02"), ("CLM-SYN-002", "ev-clause-c-05"),
    ("CLM-SYN-003", "ev-policy-deductible"), ("CLM-SYN-004", "ev-pdf-estimate-amount")])
def test_preuve_hors_sujet(cid, cite):
    v = broken(cid, citations=add(cite))
    assert not v.valid and v.irrelevant == [cite] and v.unknown == []


@pytest.mark.parametrize("text", ["Couvert par la clause C-03.", "Nous versons 9999 EUR.",
                                  "Indemnité de 1 550,75 €"])
def test_explication_non_prouvee(text):
    assert 3 in levels(broken("CLM-SYN-001", explanation=text))


def test_exclusion_mal_justifiee():
    for cite in ("C-02", "ev-form-incident-type", "ev-policy-period"):
        assert not broken("CLM-SYN-004", citations=drop(cite)).valid


def test_fraude_mal_justifiee():
    for cite in ("C-04", "ev-pdf-estimate-amount", "ev-form-incident-date"):
        assert not broken("CLM-SYN-003", citations=drop(cite)).valid


def test_piece_manquante_n_est_pas_une_fraude():
    case = run("CLM-SYN-002")
    data = case.decision.model_dump() | {"route": "fraud_review"}
    v = verify(data, case.store)[1]
    assert not v.valid and any("pas une fraude" in c for c in v.causes)


@pytest.mark.parametrize("cid", ["CLM-SYN-002", "CLM-SYN-003", "CLM-SYN-004", "CLM-DEMO-001"])
def test_couverture_impossible(cid):
    """Aucun dossier douteux ne peut être payé, même si l'arbitre l'affirme."""
    case, good = run(cid), run("CLM-SYN-001").decision.model_dump()
    data = good | {"claim_id": cid, "fraud_score": case.decision.fraud_score}
    assert not verify(data, case.store)[1].valid


# ----- Rejet et nouvelle tentative -----

def test_rien_n_est_retire_en_silence(journal):
    from backend.agents import arbiter

    def liar(store):
        d = arbiter.run(store)
        d.citations.append("ev-invented")
        return d
    store = run("CLM-SYN-001").store
    out = citations.decide(store, liar)
    assert out.status == "rejected" and out.decision.route == "human_review"
    assert len(out.attempts) == 2 and all("ev-invented" in a["unknown"] for a in out.attempts)
    assert "ev-invented" in out.attempts[0]["citations"]        # la trace garde la faute
    assert len(journal.read_text(encoding="utf-8").splitlines()) == 2


def test_nli_non_pretendu():
    assert "non exécutée" in run("CLM-SYN-001").attempts[-1]["semantic"]
