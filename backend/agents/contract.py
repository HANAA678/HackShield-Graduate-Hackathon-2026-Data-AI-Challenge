"""Raisonneur contrat : découpage par clause, recherche hybride, puis preuves contractuelles."""
import re
from ..lexical import engine
from .. import rag, semantic
from ..evidence import sha256_data, sha256_file
from ..ingest import CONTRACT, DOCS, IMAGES, files_of
from ..models import Evidence

WHAT = {"collision": "collision damage covered incident",
        "mechanical_failure": "mechanical failure breakdown", "other": "incident"}


def questions(claim):
    """Les questions dépendent du dossier : type de sinistre, pièces reçues, montant."""
    kind = WHAT.get(claim["incident_type"], "incident")
    lacks = [name for name, kinds in (("repair estimate", DOCS), ("photographs of the damage", IMAGES))
             if not files_of(claim, kinds)]
    out = [f"{kind} is it covered on the policy effective dates, consistent with the declared event",
           f"exclusion: {'mechanical failure' if 'mechanical' in kind else 'mechanical failure without insured collision'} excluded",
           "missing evidence " + " ".join(lacks) + " claimant must provide, human review",
           "material contradictions declared date, damage description, repair estimate, fraud review"]
    if claim["incident_type"] != "mechanical_failure" or not lacks:
        out.append("deductible subtracted from the eligible repair amount of an accepted claim")
    return out


def clauses(text=None):
    text = text or CONTRACT.read_text(encoding="utf-8")
    found = re.findall(r"## Clause (C-\d+) - ([^\n]+)\n+(.*?)(?=\n## |\Z)", text, re.S)
    return [{"id": i, "title": t.strip(), "text": b.strip()} for i, t, b in found]


def run(claim, policy):
    out, docs, seen = [], clauses(), set()
    qs = questions(claim)
    hits = []
    if semantic.ready():
        mode = semantic.choice() + "+mots"
        try:
            hits = [(q, score, c, mode) for q in qs for score, c in rag.search(q, docs, 1, mode)]
        except Exception as e:
            print("Recherche sémantique indisponible :", type(e).__name__)
    # Filet de sécurité lexical : les clauses utiles ne disparaissent pas.
    hits += [(q, score, c, "full") for q in qs for score, c in rag.search(q, docs, 1)]
    for q, score, c, mode in hits:
        if c["id"] in seen:
            continue
        seen.add(c["id"])
        method = "BM25 + embeddings + RRF" if mode != "full" else "BM25 + n-grammes + réordonnancement"
        model_version = engine() + (" ; " + semantic.MODELS[mode.split("+")[0]][0] if mode != "full" else "")
        out.append(Evidence(evidence_id="ev-clause-" + c["id"].lower(), source_type="contract",
                            source_ref=f"auto-policy-synthetic.md#{c['id']}", confidence=1,
                            claim=c["text"], attributes={"clause_id": c["id"]},
                            trace={"method": method + ", question : " + q,
                                   "model_version": model_version, "retrieval_score": float(score),
                                   "retrieval_rank": 1, "retrieval_mode": mode,
                                   "document": CONTRACT.name, "sha256": sha256_file(CONTRACT),
                                   "excerpt": c["text"]}))
    if policy:
        ref = f"policies.json#{policy['policy_id']}"
        trace = {"method": "Lecture directe de la police", "sha256": sha256_data(policy),
                 "document": "policies.json"}
        covered = "collision_damage" in policy["coverage"]
        name = "ev-policy-collision-coverage" if covered else "ev-policy-scope"
        out.append(Evidence(evidence_id=name, source_type="contract", source_ref=ref,
                            confidence=0.95, claim="Garanties : " + ", ".join(policy["coverage"]),
                            attributes={"collision": covered},
                            trace={**trace, "excerpt": str(policy["coverage"])}))
        out.append(Evidence(evidence_id="ev-policy-deductible", source_type="contract",
                            source_ref=ref, confidence=1,
                            claim=f"Franchise : {policy['deductible_eur']} EUR.",
                            attributes={"deductible_eur": policy["deductible_eur"]},
                            trace={**trace, "excerpt": f"deductible_eur = {policy['deductible_eur']}"}))
        if "effective_from" in policy:
            a, b = policy["effective_from"], policy["effective_to"]
            out.append(Evidence(evidence_id="ev-policy-period", source_type="contract",
                                source_ref=ref, confidence=1,
                                claim=f"Police valable du {a} au {b}.",
                                attributes={"from": a, "to": b},
                                trace={**trace, "excerpt": f"{a} - {b}"}))
    return out
