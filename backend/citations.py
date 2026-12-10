"""Contrôle des décisions de l'arbitre, à trois niveaux.

1. Structure   : format, champs, types, cohérence des valeurs.
2. Références  : chaque preuve citée existe dans CE dossier ; chaque clause vient du contrat.
3. Justification : les preuves citées soutiennent la conclusion (faits, dates, calculs).

Le niveau 3 vérifie des faits structurés par des règles déterministes. Il ne comprend pas le
langage : aucun modèle NLI n'est installé, et le rapport le dit."""
import json
import re
from pydantic import BaseModel, ValidationError
from . import evidence, guard
from .agents.audit import STORY, basis, contradictions, damage, value
from .agents.fraud import MATERIAL, THRESHOLD
from .errors import CitationInvalid
from .ingest import ROOT
from .models import Decision

LOG = ROOT / "results/rejected.jsonl"
TRIES = 2


class Check(BaseModel):
    level: int
    name: str
    ok: bool
    detail: str = ""


class Verdict(BaseModel):
    valid: bool
    state: str = "ok"
    checks: list[Check] = []
    unknown: list[str] = []             # citations qui n'existent pas
    irrelevant: list[str] = []          # citations réelles mais hors sujet
    semantic: str = "non exécutée : aucun modèle NLI installé"

    @property
    def causes(self):
        return [f"Niveau {c.level}, {c.name} : {c.detail}" for c in self.checks if not c.ok]


class Outcome(BaseModel):
    decision: Decision
    status: str
    attempts: list[dict]


# ---------- Niveau 1 : structure ----------

def level1(raw, store):
    checks = []

    def say(name, ok, detail=""):
        checks.append(Check(level=1, name=name, ok=ok, detail="" if ok else detail))

    try:
        d = Decision.model_validate(raw.model_dump() if isinstance(raw, BaseModel) else raw)
        say("format", True)
    except (ValidationError, TypeError) as e:
        text = " ; ".join(f"{'.'.join(map(str, x['loc'])) or 'sortie'} : {x['msg']}"
                          for x in e.errors()[:4]) if isinstance(e, ValidationError) else str(e)
        say("format", False, "Sortie mal formée. " + text)
        return None, checks
    say("dossier", d.claim_id == store.claim_id, f"La décision concerne {d.claim_id}.")
    say("explication", bool(d.explanation.strip()), "Aucune explication.")
    say("citations uniques", len(set(d.citations)) == len(d.citations), "Citations répétées.")
    say("revue", d.needs_human_review == (d.route != "automatic"),
        "needs_human_review contredit la route.")
    say("route", (d.decision == "undetermined") == (d.route != "automatic"),
        f"La décision {d.decision} est incompatible avec la route {d.route}.")
    if d.decision == "covered":
        say("montant", d.eligible_amount_eur is not None and d.eligible_amount_eur >= 0,
            "Une prise en charge doit indiquer un montant positif.")
    else:
        say("montant", not d.eligible_amount_eur, "Montant accordé sans prise en charge.")
    score = store.fraud.score if store.fraud.assessed else None
    say("score de fraude", d.fraud_score == score,
        f"Score {d.fraud_score} différent du registre ({score}).")
    return d, checks


# ---------- Niveau 2 : références ----------

def is_clause(c):
    return re.fullmatch(r"C-\d{2}", c) is not None


def missing(decision, store):
    """Citations qui ne correspondent à aucune preuve de ce dossier."""
    out = []
    for c in decision.citations:
        e = store.get("ev-clause-" + c.lower() if is_clause(c) else c)
        real = e is not None
        if real and (is_clause(c) or c.startswith("ev-clause-")):
            # Une clause doit être une vraie preuve issue du contrat.
            real = e.source_type == "contract" and (
                e.attributes.get("clause_id") == e.evidence_id.removeprefix("ev-clause-").upper())
        if not real:
            out.append(c)
    return out


def level2(d, store):
    bad = missing(d, store)
    foreign = [c for c in bad if "CLM-" in c]
    detail = "Citations inexistantes : " + ", ".join(bad) + "."
    if foreign:
        detail += " Référence à un autre dossier : " + ", ".join(foreign) + "."
    return bad, [Check(level=2, name="existence", ok=not bad, detail=detail if bad else ""),
                 Check(level=2, name="au moins une preuve",
                       ok=any(c.startswith("ev-") for c in d.citations),
                       detail="Aucun evidence_id cité.")]


# ---------- Niveau 3 : justification ----------

def number(text):
    from .agents.pdf import parse_amount
    return parse_amount(text)


def level3(d, store):
    cited, checks = set(d.citations), []
    clash = contradictions(store)

    def say(name, ok, detail):
        checks.append(Check(level=3, name=name, ok=bool(ok), detail="" if ok else detail))

    def cites(name, *ids):
        absent = [i for i in ids if i not in cited]
        say(name, not absent, "Non cité : " + ", ".join(absent) + ".")

    kind = value(store, "ev-form-incident-type", "incident_type")
    date, period = value(store, "ev-form-incident-date", "incident_date"), store.get("ev-policy-period")
    in_period = bool(date and period
                     and period.attributes["from"] <= date <= period.attributes["to"])

    if d.decision == "covered":
        hurt = damage(store)
        est = value(store, "ev-pdf-estimate-amount", "amount_eur")
        ded = value(store, "ev-policy-deductible", "deductible_eur")
        say("sinistre", kind == "collision", f"Type déclaré : {kind}.")
        cites("garantie", "ev-policy-collision-coverage", "ev-clause-c-01", "C-01")
        say("garantie active", value(store, "ev-policy-collision-coverage", "collision") is True,
            "La garantie collision n'est pas prouvée.")
        cites("période", "ev-form-incident-date", "ev-policy-period")
        say("date couverte", in_period, "Le sinistre n'est pas dans la période de la police.")
        say("dommage", hurt and cited & set(hurt), "Aucun dommage prouvé n'est cité.")
        cites("justificatifs", "ev-pdf-estimate-amount", "ev-policy-deductible",
              "ev-clause-c-05", "C-05")
        good = est is not None and ded is not None and d.eligible_amount_eur is not None and abs(
            d.eligible_amount_eur - max(0, est - ded)) < 0.005
        say("calcul", good, f"Montant {d.eligible_amount_eur} différent de devis {est} "
                            f"moins franchise {ded}.")
        say("absence de doute", store.consistency.status == "consistent" and not clash
            and store.fraud.assessed and store.fraud.score < THRESHOLD,
            "Le dossier contient un doute ou une contradiction.")
        relevant = {"ev-form-incident-date", "ev-form-incident-type", "ev-form-amount",
                    "ev-pdf-estimate-amount", "ev-policy-collision-coverage", "ev-policy-period",
                    "ev-policy-deductible", "ev-clause-c-01", "ev-clause-c-05", "C-01", "C-05", *hurt}
    elif d.decision == "not_covered":
        say("sinistre", kind == "mechanical_failure", f"Type déclaré : {kind}.")
        say("récit", not any(c["kind"] in STORY for c in clash),
            "Le récit ou le message vocal contredit le type déclaré.")
        cites("exclusion", "ev-form-incident-type", "ev-clause-c-02", "C-02")
        cites("période", "ev-form-incident-date", "ev-policy-period")
        say("police", in_period and cited & {"ev-policy-scope", "ev-policy-collision-coverage"},
            "La police applicable n'est pas prouvée.")
        relevant = {"ev-form-incident-date", "ev-form-incident-type", "ev-policy-scope",
                    "ev-policy-collision-coverage", "ev-policy-period", "ev-clause-c-02", "C-02"}
    elif d.route == "fraud_review":
        pairs = [c for c in clash if c["kind"] in MATERIAL]
        say("seuil", store.fraud.assessed and store.fraud.score >= THRESHOLD,
            "Le score n'atteint pas le seuil de revue fraude.")
        say("contradiction", pairs, "Revue fraude sans contradiction : une pièce manquante "
                                    "n'est pas une fraude.")
        cites("preuves du signal", *{i for c in pairs for i in c["ids"]}, "ev-clause-c-04", "C-04")
        relevant = {i for c in clash for i in c["ids"]} | {
            "ev-form-amount", "ev-clause-c-01", "ev-clause-c-04", "C-01", "C-04"}
    else:
        base = set(basis(store))
        say("motif", cited & (base | {"C-03"}), "La revue humaine ne cite aucun motif.")
        relevant = base | {"ev-clause-c-03", "C-03"}

    out = sorted(c for c in cited if c not in relevant)
    say("pertinence", not out, "Preuves sans rapport avec la conclusion : " + ", ".join(out) + ".")
    # L'explication ne doit citer ni clause ni montant absents des preuves.
    loose = sorted(set(re.findall(r"C-\d{2}", d.explanation)) - cited)
    say("clauses de l'explication", not loose, "Clauses non citées : " + ", ".join(loose) + ".")
    known = [x for x in (value(store, "ev-pdf-estimate-amount", "amount_eur"),
                         value(store, "ev-policy-deductible", "deductible_eur"),
                         value(store, "ev-form-amount", "amount_eur"), d.eligible_amount_eur)
             if x is not None]
    odd = [t for t in re.findall(r"(\d[\d.,]*)\s*(?:EUR|€)", d.explanation)
           if not any(abs(number(t) - k) < 0.01 for k in known)]
    say("montants de l'explication", not odd, "Montants inconnus : " + ", ".join(odd) + ".")
    return out, checks


# ---------- Ensemble ----------

def verify(raw, store):
    """Retourne (décision ou None, verdict)."""
    d, checks = level1(raw, store)
    if d is None or not all(c.ok for c in checks):
        return d, Verdict(valid=False, state="extraction_failed", checks=checks)
    unknown, more = level2(d, store)
    checks += more
    if not all(c.ok for c in more):
        return d, Verdict(valid=False, state="citation_invalid", checks=checks, unknown=unknown)
    irrelevant, more = level3(d, store)
    checks += more
    ok = all(c.ok for c in more)
    return d, Verdict(valid=ok, state="ok" if ok else "citation_invalid", checks=checks,
                      irrelevant=irrelevant)


def check(decision, store):
    """Lève CitationInvalid si la décision ne passe pas les trois niveaux."""
    _, v = verify(decision, store)
    if not v.valid:
        raise CitationInvalid(" ".join(v.causes))


def record(entry):
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def decide(store, arbiter, tries=TRIES, origin="dossier", run_id=""):
    """Interroge l'arbitre sur un registre contrôlé. Après `tries` rejets : un humain."""
    evidence.check(store)               # rien de non conforme n'atteint l'arbitre
    attempts = []
    for n in range(1, tries + 1):
        raw, view = None, evidence.blind_view(store)
        try:
            with guard.blind():
                raw = arbiter(view)
            d, v = verify(raw, store)
        except Exception as e:          # modèle en panne, accès interdit...
            d, v = None, Verdict(valid=False, state=getattr(e, "state", "extraction_failed"),
                                 checks=[Check(level=1, name="exécution", ok=False,
                                               detail=str(e) or type(e).__name__)])
        attempts.append({"attempt": n, "valid": v.valid, "state": v.state, "causes": v.causes,
                         "citations": list(d.citations) if d else [],
                         **v.model_dump(include={"checks", "unknown", "irrelevant", "semantic"})})
        if v.valid:
            return Outcome(decision=d, status="validated", attempts=attempts)
        record({"at": evidence.now(), "claim_id": store.claim_id, "run_id": run_id,
                "origin": origin, "state": v.state, "attempt": n, "detail": " ".join(v.causes)})
    return Outcome(decision=fallback(store, "Réponses de l'arbitre rejetées : revue humaine."),
                   status="rejected", attempts=attempts)


def fallback(store, text):
    """Décision de sécurité. Elle n'accorde et ne refuse rien."""
    cites = [c for c in ("ev-form-incident-date", "ev-clause-c-03", "C-03")
             if store.get("ev-clause-c-03" if c == "C-03" else c)]
    return Decision(claim_id=store.claim_id, decision="undetermined", route="human_review",
                    fraud_score=store.fraud.score if store.fraud.assessed else None,
                    fraud_signals=store.fraud.signals, citations=cites, confidence=0,
                    needs_human_review=True, explanation=text)
