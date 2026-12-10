"""Coordinateur déterministe : du code, jamais un LLM. Le graphe va toujours au bout."""
import asyncio
import time
import uuid
from . import citations, evidence, ingest
from .agents import arbiter, audio, audit, contract, form, fraud, image, pdf, writer
from .errors import AgentError
from .evidence import EvidenceRegistry
from .models import AgentRun, Case, Consistency, EvidenceStore, Fraud

STATES = ("invalid_input", "low_quality", "extraction_failed", "citation_invalid",
          "needs_human_review")


async def call(name, fn, *args, runs, default, retries=2, pause=0.1):
    """Lance un agent. Une panne devient un état, jamais un plantage."""
    start = time.perf_counter()
    for attempt in range(1, retries + 2):
        try:
            result, status, detail = await asyncio.to_thread(fn, *args), "ok", ""
            if result == []:
                status = "skipped"
            break
        except Exception as e:
            result, detail = default, str(e)
            status = e.state if isinstance(e, AgentError) else "extraction_failed"
            if not getattr(e, "retry", False) or attempt > retries:
                break
            await asyncio.sleep(pause * attempt)
    runs.append(AgentRun(agent=name, status=status, detail=detail, attempts=attempt,
                         ms=round((time.perf_counter() - start) * 1000, 2)))
    return result


async def process(claim, policy, agents=None, origin="dossier"):
    # `agents` permet aux tests de remplacer un agent par un agent défaillant.
    a = {"form": form.run, "image": image.run, "pdf": pdf.run, "audio": audio.run,
         "contract": contract.run, "fraud": fraud.run, "audit": audit.run,
         "arbiter": arbiter.run, "writer": writer.run, **(agents or {})}
    start, runs, run_id = time.perf_counter(), [], uuid.uuid4().hex[:12]
    registry = EvidenceRegistry(claim["claim_id"], run_id)

    # 1. Validation et classification
    try:
        errors = ["invalid_input : " + i for i in ingest.validate(claim, policy)]
    except AgentError as e:
        errors = [f"{e.state} : {e}"]
    runs.append(AgentRun(agent="validation", status="invalid_input" if errors else "ok",
                         detail=" ".join(errors)))
    domain = await call("classifier", ingest.classify, claim, runs=runs, default="unknown")

    def admit(outputs):
        """Fait passer les preuves par le registre, puis contrôle le schéma officiel."""
        t, refused = time.perf_counter(), []
        for agent, raws in outputs:
            refused += registry.collect(raws, agent)
        notes = [f"preuve rejetée, {r.evidence_id} : {' '.join(r.reasons)}" for r in refused]
        notes += evidence.schema_errors(registry.store().model_dump(mode="json"))
        errors.extend("extraction_failed : " + n for n in notes)
        runs.append(AgentRun(agent="registry", status="extraction_failed" if notes else "ok",
                             detail=" ".join(notes),
                             ms=round((time.perf_counter() - t) * 1000, 2)))

    fraud_result = Fraud()
    if domain == "auto":
        # 2. Spécialistes en parallèle
        names = ("form", "image", "pdf", "audio")
        parts = await asyncio.gather(*[
            call(n, a[n], claim, runs=runs, default=[]) for n in names])
        # 3. EvidenceStore : contrôle à l'entrée
        admit(zip(names, parts))
        # 4. Contrat et fraude en parallèle
        ev, fraud_result = await asyncio.gather(
            call("contract", a["contract"], claim, policy, runs=runs, default=[]),
            call("fraud", a["fraud"], registry.store(), runs=runs, default=Fraud()))
        admit([("contract", ev)])
    else:
        errors.append(f"needs_human_review : domaine « {domain} » hors du périmètre auto")

    # 5. Audit : toute panne d'un agent devient une anomalie (un message vocal non lu aussi)
    skip = {"validation", "registry"}
    errors += [f"{r.status} : {r.agent} {r.detail}" for r in runs
               if r.status not in ("ok", "skipped") and r.agent not in skip]
    consistency = await call(
        "audit", a["audit"], registry.store(fraud_result), errors, runs=runs,
        default=Consistency(status="ambiguous", issues=["Audit indisponible"]))

    # 6. Scellement, puis arbitre aveugle et contrôle à trois niveaux
    t, attempts, tries = time.perf_counter(), [], 1
    try:
        store = registry.seal(fraud_result, consistency)
        broken = ""
    except Exception as e:
        store, broken = EvidenceStore(claim_id=claim["claim_id"]), str(e)
        errors.append("extraction_failed : " + broken)
    if store.evidences:
        out = await asyncio.to_thread(citations.decide, store, a["arbiter"],
                                      origin=origin, run_id=run_id)
        decision, outcome, attempts, tries = out.decision, out.status, out.attempts, len(out.attempts)
        bad = [x for x in attempts if not x["valid"]]
        errors += [f"{x['state']} : {' '.join(x['causes'])}" for x in bad]
        status = bad[-1]["state"] if bad else "ok"
    else:
        # Aucune preuve : rien à citer, donc aucune décision possible.
        outcome, status = "no_evidence", "needs_human_review"
        decision = citations.fallback(store, "Aucune preuve exploitable : " + " ".join(errors))
    runs.append(AgentRun(agent="arbiter", status=status, attempts=tries,
                         ms=round((time.perf_counter() - t) * 1000, 2)))

    # 7. Lettre
    letter = await call("writer", a["writer"], decision, runs=runs, default="")
    seen = [r.status for r in runs] + [e.split(" : ")[0] for e in errors]
    if decision.needs_human_review:
        seen.append("needs_human_review")
    return Case(claim=claim, policy=policy, store=store, decision=decision, letter=letter,
                run_id=run_id, status=outcome, audit=registry.audit, rejected=registry.rejected,
                attempts=[{**x, "checks": [c.model_dump() if hasattr(c, "model_dump") else c
                                           for c in x["checks"]]} for x in attempts],
                states=[s for s in STATES if s in seen], runs=runs, errors=errors,
                ms=round((time.perf_counter() - start) * 1000, 2))
