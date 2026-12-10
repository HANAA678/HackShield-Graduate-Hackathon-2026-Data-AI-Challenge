"""Laboratoire des preuves : onze attaques contre le vrai moteur, sur une copie du dossier.

Chaque test injecte une faute à l'endroit où elle pourrait arriver, puis observe. Le résultat
n'est pas écrit d'avance : `caught` est calculé à partir de ce que le moteur a réellement fait."""
import tempfile
from pathlib import Path
from . import board, quality
from .agents import arbiter, audio, contract, form, image, pdf
from .agents.audit import value
from .ingest import DOCS, IMAGES
from .orchestrator import process

TESTS = {
    "remove_evidence": "Supprimer une preuve",
    "change_date": "Modifier la date",
    "change_amount": "Modifier le montant",
    "unknown_id": "Citer une preuve inexistante",
    "irrelevant": "Citer une preuve hors sujet",
    "duplicate": "Dupliquer un identifiant",
    "confidence": "Confiance supérieure à 1",
    "bad_source": "Source invalide",
    "unreadable": "Document illisible",
    "raw_access": "Arbitre qui ouvre une pièce",
    "wrong_amount": "Indemnité mal calculée",
}
AGENTS = {"form": form.run, "image": image.run, "pdf": pdf.run, "audio": audio.run,
          "contract": contract.run}


def filtered(change):
    """Agents dont les sorties passent par `change(liste)` avant d'arriver au registre."""
    def wrap(fn):
        return lambda *args: change(fn(*args))
    return {name: wrap(fn) for name, fn in AGENTS.items()}


def altered(target, **fields):
    """Remplace des champs d'une preuve par des valeurs fautives."""
    return filtered(lambda items: [{**e.model_dump(), "trace": e.trace, **fields}
                                   if e.evidence_id == target else e for e in items])


def cheating(change):
    """Arbitre dont la réponse est modifiée, à chaque tentative."""
    def run(store):
        d = arbiter.run(store)
        change(d, store)
        return d
    return {"arbiter": run}


def summary(case):
    return {"title": board_title(case), "decision": case.decision.decision,
            "route": case.decision.route, "amount": case.decision.eligible_amount_eur,
            "evidences": len(case.store.evidences), "rejected": len(case.rejected),
            "status": case.status, "completeness_pct": quality.report(case)["completeness_pct"]}


def board_title(case):
    d = case.decision
    return {"covered": "Pris en charge", "not_covered": "Non couvert"}.get(
        d.decision, "Revue fraude" if d.route == "fraud_review" else "Revue humaine")


async def run(case, test, evidence_id=None):
    if test not in TESTS:
        raise KeyError(test)
    claim = {**case.claim, "files": list(case.claim["files"])}
    ids = [e.evidence_id for e in case.store.evidences]
    if not ids:
        raise ValueError("Ce dossier ne contient aucune preuve à perturber.")
    target = evidence_id or ("ev-pdf-estimate-amount" if "ev-pdf-estimate-amount" in ids
                             else "ev-form-amount")
    if target not in ids:
        raise ValueError("Preuve inconnue dans ce dossier.")
    agents, what = {}, ""

    with tempfile.TemporaryDirectory() as tmp:
        if test == "remove_evidence":
            what = f"La preuve {target} est retirée avant le registre."
            agents = filtered(lambda items: [e for e in items if e.evidence_id != target])
        elif test == "change_date":
            claim["incident_date"] = "2027-03-15"
            what = "La date du sinistre devient le 15/03/2027."
        elif test == "change_amount":
            claim["amount_eur"] = float(claim["amount_eur"]) * 6
            what = f"Le montant déclaré passe à {board.eur(claim['amount_eur'])}."
        elif test == "unknown_id":
            what = "L'arbitre cite « ev-invented », qui n'existe pas."
            agents = cheating(lambda d, s: d.citations.append("ev-invented"))
        elif test == "irrelevant":
            # Une vraie clause du contrat, mais sans rapport avec la conclusion.
            off = "ev-clause-c-05" if case.decision.decision != "covered" else "ev-clause-c-02"
            what = f"L'arbitre cite {off}, qui existe mais ne concerne pas la conclusion."
            agents = cheating(lambda d, s: d.citations.append(off))
        elif test == "duplicate":
            what = f"Deux preuves différentes portent l'identifiant {target}."
            agents = filtered(lambda items: [x for e in items for x in (
                [e, {**e.model_dump(), "claim": "Version contradictoire."}]
                if e.evidence_id == target else [e])])
        elif test == "confidence":
            what = f"La confiance de {target} vaut 1,4."
            agents = altered(target, confidence=1.4)
        elif test == "bad_source":
            what = f"La source de {target} devient « rumeur »."
            agents = altered(target, source_type="rumeur")
        elif test == "unreadable":
            bad = Path(tmp) / "illisible.pdf"
            bad.write_bytes(b"ceci n'est pas un PDF")
            claim["files"] = [f for f in claim["files"]
                              if Path(f).suffix.lower() not in DOCS] + [str(bad)]
            what = "Le devis est remplacé par un PDF abîmé."
        elif test == "raw_access":
            secret = Path(tmp) / "piece.txt"
            secret.write_text("pièce confidentielle", encoding="utf-8")
            raw = [f for f in claim["files"] if Path(f).suffix.lower() in DOCS | IMAGES]
            path = raw[0] if raw else str(secret)
            what = "L'arbitre essaie d'ouvrir une pièce d'origine."
            agents = cheating(lambda d, s: Path(path).read_bytes())
        else:
            def inflate(d, s):
                base = d.eligible_amount_eur if d.eligible_amount_eur is not None else (
                    value(s, "ev-pdf-estimate-amount", "amount_eur") or 0)
                d.eligible_amount_eur = base + 500
            what = "L'arbitre ajoute 500 € à l'indemnité."
            agents = cheating(inflate)
        after = await process(claim, case.policy, agents, origin="laboratoire")

    before, now = summary(case), summary(after)
    reasons = [f"{r.evidence_id} : {' '.join(r.reasons)}" for r in after.rejected]
    reasons += [c for a in after.attempts for c in a["causes"]]
    reasons += [f"{r.agent} : {r.detail}" for r in after.runs
                if r.status in ("low_quality", "extraction_failed") and r.detail
                and r.agent not in ("registry", "arbiter")]
    reasons += [board.simple(i) for i in after.store.consistency.issues
                if i not in case.store.consistency.issues]
    # Le moteur a-t-il bloqué la faute, ou l'a-t-il laissée produire une décision automatique ?
    blocked = bool(after.rejected) or any(not a["valid"] for a in after.attempts)
    moved = (before["decision"], before["route"]) != (now["decision"], now["route"])
    unaffected = after.decision.needs_human_review or after.decision.decision == "not_covered"
    if blocked:
        verdict = "Faute bloquée"
    elif moved or reasons:
        verdict = "Faute détectée"
    else:
        verdict = "Sans effet sur ce dossier"
    safe = blocked or moved or unaffected
    return {"test": test, "title": TESTS[test], "injected": what, "before": before, "after": now,
            "verdict": verdict, "safe": safe, "states": after.states,
            "reasons": list(dict.fromkeys(r for r in reasons if r)),
            "attempts": [{"attempt": a["attempt"], "valid": a["valid"], "causes": a["causes"]}
                         for a in after.attempts]}
