"""Traçabilité : document -> agent -> preuve -> contrôle -> arbitre -> décision."""
from pathlib import Path
from . import links, board, quality
from .agents.audit import contradictions

# Preuves réellement lues par chaque contrôle (voir fraud.py et audit.py)
READS = {"Fraude": {"ev-form-amount", "ev-form-incident-type", "ev-form-incident-date",
                    "ev-pdf-estimate-amount"},
         "Cohérence": {"ev-form-incident-type", "ev-form-incident-date", "ev-form-amount",
                       "ev-pdf-estimate-amount", "ev-policy-period", "ev-policy-deductible"}}
AGENTS = {"form": "Formulaire", "image": "Image", "pdf": "Devis", "audio": "Audio",
          "contract": "Contrat"}


def cards(case):
    s, d = case.store, case.decision
    clash, said = contradictions(s), board.phrases(s, d)
    files = {Path(f).name: f"/claims/{case.claim['claim_id']}/files/{n}"
             for n, f in enumerate(case.claim["files"])}
    out = []
    for e in s.evidences:
        a = case.audit.get(e.evidence_id)
        state, why = quality.status(e, s)
        controls = [n for n, ids in READS.items()
                    if e.evidence_id in ids or (n == "Cohérence" and e.source_type == "image")]
        if e.source_type == "contract":
            controls.insert(0, "Contrat")
        used = e.evidence_id in d.citations
        out.append({
            "evidence_id": e.evidence_id, "text": board.label(e), "claim": e.claim,
            "source_type": e.source_type, "source_ref": e.source_ref,
            "confidence": e.confidence, "attributes": e.attributes,
            "agent": AGENTS.get(a.agent, a.agent) if a else None,
            "audit": a.model_dump(exclude_none=True) if a else None,
            "document_url": files.get(a.document) if a and a.document else None,
            "status": state, "reason": why, "used": used, "controls": controls,
            "conclusions": [t for t, ids in said if e.evidence_id in ids] if used else [],
            "contradictions": [{"with": next(i for i in c["ids"] if i != e.evidence_id),
                                "text": c["text"]} for c in clash if e.evidence_id in c["ids"]],
        })
    for r in case.rejected:
        out.append({"evidence_id": r.evidence_id, "text": "Preuve rejetée", "claim": "",
                    "source_type": None, "source_ref": None, "confidence": None,
                    "attributes": {}, "agent": AGENTS.get(r.agent, r.agent), "audit": None,
                    "document_url": None, "status": "rejected", "reason": " ".join(r.reasons),
                    "used": False, "controls": [], "conclusions": [], "contradictions": []})
    return out


def make(case):
    d = case.decision
    return {"claim_id": case.claim["claim_id"], "run_id": case.run_id, "status": case.status,
            "cards": cards(case), "quality": quality.report(case), "links": links.make(case.store), "attempts": case.attempts,
            "decision": {"decision": d.decision, "route": d.route, "explanation": d.explanation,
                         "amount": d.eligible_amount_eur}}
