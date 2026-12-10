"""« Et si ? » : quels changements feraient aboutir le dossier ? Le vrai moteur est réexécuté.

Réservé au gestionnaire : un client malhonnête pourrait s'en servir. Ce sont des hypothèses, pas
des preuves : rien n'est enregistré."""
import tempfile
from itertools import combinations
from pathlib import Path
from .agents.audit import contradictions, value
from .ingest import AUDIO, DOCS, IMAGES
from .orchestrator import process

MAX_TOGETHER = 3


def without(files, kinds):
    return [f for f in files if Path(f).suffix.lower() not in kinds]


def options(case, tmp):
    """{code: (phrase, fonction qui modifie le dossier et la police)}"""
    s, claim, out = case.store, case.claim, {}
    if claim["incident_type"] != "collision" or not s.get("ev-form-incident-type"):
        kinds = {c["kind"] for c in contradictions(s)}
        if kinds & {"story", "audio_type", "statement_type"}:
            out["story"] = ("le récit confirme la panne", lambda c, p: c.update(
                description="", files=without(c["files"], AUDIO)))
        return out
    est = value(s, "ev-pdf-estimate-amount", "amount_eur")
    kinds = {c["kind"] for c in contradictions(s)}
    issues = " ".join(s.consistency.issues).lower()
    quote = Path(tmp) / "devis.txt"
    redo = est is None or kinds & {"estimate_date", "zone", "quotes"} or any(
        w in issues for w in ("date du devis", "ocr est", "autre document"))
    if redo:
        total = est if est is not None else claim["amount_eur"]
        quote.write_text(f"Montant total TTC : {total:.2f} EUR\nDate du devis : {claim['incident_date']}\n",
                         encoding="utf-8")
        out["quote"] = ("un devis lisible, daté d'après le sinistre, pour la zone photographiée"
                        if est is not None else "un devis lisible, conforme au montant déclaré",
                        lambda c, p: c.update(files=[*without(c["files"], DOCS), str(quote)]))
    if "amount" in kinds:
        out["amount"] = (f"un montant déclaré égal au devis ({est:g} EUR)",
                         lambda c, p: c.update(amount_eur=est))
    hurt = [e for e in s.of("image") if e.attributes.get("severity") not in (None, "none", "uncertain")]
    if not hurt or "reuse" in kinds or "zone_told" in kinds:
        photo = Path(tmp) / "photo.svg"
        photo.write_text("<svg><desc>Dommage visible.</desc></svg>", encoding="utf-8")
        out["photo"] = ("une nouvelle photo nette du dommage", lambda c, p: c.update(
            files=[*without(c["files"], IMAGES), str(photo)], reused=False))
    if kinds & {"story", "audio_date", "audio_type", "statement_date", "statement_type", "zone_told"}:
        out["story"] = ("des explications du client qui lèvent la contradiction",
                        lambda c, p: c.update(description="", files=[
                            f for f in without(c["files"], AUDIO) if "constat" not in _text(f)]))
    if case.policy and not s.get("ev-policy-period"):
        day = claim["incident_date"]
        out["period"] = ("la période du contrat, si elle couvre la date du sinistre",
                         lambda c, p: p.update(effective_from=day, effective_to=day))
    return out


def _text(f):
    try:
        return Path(f).read_text(encoding="utf-8").lower() if str(f).endswith(".txt") else ""
    except (OSError, UnicodeDecodeError):
        return ""


async def explain(case):
    """Plus petits ensembles de changements qui mènent à une décision automatique."""
    with tempfile.TemporaryDirectory() as tmp:
        async def attempt(codes):
            claim = {**case.claim, "files": list(case.claim["files"])}
            policy = dict(case.policy) if case.policy else None
            for c in codes:
                opts[c][1](claim, policy)
            return (await process(claim, policy, origin="essai")).decision

        opts, ways, tried = options(case, tmp), [], 0
        if case.decision.route == "automatic":
            return {"status": "decided", "ways": [], "tipping": await tipping(case), "tried": 0}
        for size in range(1, min(MAX_TOGETHER, len(opts)) + 1):
            for codes in combinations(opts, size):
                tried += 1
                d = await attempt(codes)
                if d.route == "automatic":
                    ways.append({"changes": [opts[c][0] for c in codes], "decision": d.decision,
                                 "amount": d.eligible_amount_eur})
            if ways:
                break                   # on ne garde que les plus petits ensembles
    return {"status": "open" if ways else "stuck", "ways": ways, "tipping": [], "tried": tried}


async def tipping(case):
    """Pour un dossier déjà décidé : ce qui le ferait basculer, vérifié une hypothèse à la fois."""
    out, claim = [], case.claim
    est = value(case.store, "ev-pdf-estimate-amount", "amount_eur")
    tries = [("sans le devis", {"files": without(claim["files"], DOCS)})] if est else []
    if case.store.of("image"):
        tries.append(("sans la photo", {"files": without(claim["files"], IMAGES)}))
    if case.decision.decision == "covered":
        tries.append((f"avec un montant déclaré de {round(est * 1.5 + 1):g} EUR",
                      {"amount_eur": round(est * 1.5 + 1)}))
    for text, change in tries:
        r = await process({**claim, **change}, case.policy, origin="essai")
        if r.decision.route != case.decision.route or r.decision.decision != case.decision.decision:
            out.append({"change": text, "route": r.decision.route})
    return out
