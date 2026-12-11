"""API VeriClaim. Lancement : python -m uvicorn backend.main:app --reload"""
import asyncio
import json
import re
import threading
import uuid
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Literal
from fastapi import FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from . import (assistant, auth, board, citations, counterfactual, db, evidence, evidence_lab, ingest, ocr, prints, quality, recovery,
               simulate, speech, trace, vision, semantic, config)
from .orchestrator import process

CASES = {}                      # copie en mémoire de la base
UPLOADS = ingest.ROOT / "uploads"
MAX_BYTES = 10_000_000
Files = Annotated[list[UploadFile], File()]


def warm_up():
    """Charge les modèles installés en arrière-plan : le premier dossier n'attend pas."""
    for model in (vision, ocr):
        try:
            if model.ready():
                model.load(*([vision.MODEL.stat().st_mtime_ns] if model is vision else []))
        except Exception as e:
            print("Modèle non chargé :", e)


@asynccontextmanager
async def lifespan(_):
    """Au démarrage : 5 dossiers officiels + dossiers sauvegardés, tous recalculés."""
    CASES.clear()
    if auth.enabled():
        auth.accounts()                 # crée les comptes de démonstration la première fois
    saved = {c.claim["claim_id"]: c for c in db.load_all()}
    todo = [(c["claim_id"], c, p) for c, p in ingest.load_official()]
    known = {t[0] for t in todo}
    todo += [(i, c.claim, c.policy) for i, c in saved.items() if i not in known]
    for claim_id, claim, policy in todo:
        old = saved.get(claim_id)
        if old:
            extra = [f for f in old.claim["files"] if f.startswith(str(UPLOADS))]
            claim = {**claim, "files": [*dict.fromkeys(extra + claim["files"])]}
        case = await process(claim, policy)
        if old:
            case.review, case.contested = old.review, old.contested
            case.client_docs = old.client_docs
        CASES[claim_id] = case
    threading.Thread(target=warm_up, daemon=True).start()
    yield


app = FastAPI(title="VeriClaim", lifespan=lifespan)


# ---------- Connexion et droits ----------

SAFE = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer"}


JOURNAL = ingest.ROOT / "journal.jsonl"


def record(request, status):
    """Journal des actions (dépôt, décision, connexion), sans contenu ni mot de passe."""
    if request.method == "GET":
        return
    user = request.state.user
    row = {"quand": datetime.now(timezone.utc).isoformat(timespec="seconds"), "qui": user and user["name"],
           "action": f"{request.method} {request.url.path}", "statut": status}
    try:
        with JOURNAL.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass                            # le journal ne bloque jamais un dossier


@app.middleware("http")
async def guard_access(request: Request, call_next):
    request.state.user = auth.who(request.cookies.get(auth.COOKIE)) if auth.enabled() else None
    if auth.enabled():
        code = auth.refusal(request.method, request.url.path, request.state.user,
                            lambda i: CASES[i].claim.get("owner") if i in CASES else None)
        if code:
            text = {401: "Connexion nécessaire", 403: "Accès interdit", 404: "Dossier inconnu"}[code]
            return JSONResponse({"detail": text}, code)
    response = await call_next(request)
    record(request, response.status_code)
    for name, text in SAFE.items():
        response.headers.setdefault(name, text)
    return response


class Login(BaseModel):
    name: str = Field(max_length=60)
    password: str = Field(max_length=200)


@app.post("/login")
def login(body: Login, response: Response):
    try:
        token = auth.login(body.name.strip(), body.password)
    except PermissionError:
        raise HTTPException(429, "Trop d'essais. Attendez une minute.") from None
    if not token:
        raise HTTPException(401, "Nom ou mot de passe incorrect")
    response.set_cookie(auth.COOKIE, token, httponly=True, samesite="strict",
                        max_age=auth.HOURS * 3600)
    return {"role": auth.who(token)["role"]}


@app.post("/logout")
def logout(request: Request, response: Response):
    auth.SESSIONS.pop(request.cookies.get(auth.COOKIE, ""), None)
    response.delete_cookie(auth.COOKIE)
    return {"ok": True}


@app.get("/me")
def me(request: Request):
    u = request.state.user
    return {"auth": auth.enabled(), "name": u and u["name"], "role": u and u["role"]}


def is_client(request):
    return bool(request.state.user) and request.state.user["role"] == "client"


def public_view(data):
    """Ce que le client peut savoir : ni score, ni signal, ni preuve interne."""
    d, r, s = data["decision"], data["board"]["r"], data["store"]
    data["decision"] = d.model_copy(update={
        "route": "human_review" if d.route == "fraud_review" else d.route, "fraud_score": None,
        "fraud_signals": [], "citations": [], "confidence": 0, "explanation": ""})
    data["store"] = {"claim_id": s.claim_id, "evidences": [], "consistency": {"status": "ambiguous"}}
    data["board"]["r"] = {**r, "ev": [], "tags": [], "f": None, "sig": [], "issues": [], "pairs": [],
                          "cites": [], "phrases": [], "route": data["decision"].route}
    if d.decision == "undetermined":
        data["letter"] = ""
    if data["review"]:
        data["review"] = {**data["review"], "reason": "", "citations": []}
    return {**data, "runs": [], "issues": []}


def find(claim_id):
    if claim_id not in CASES:
        raise HTTPException(404, "Dossier inconnu")
    return CASES[claim_id]


def keep(case):
    CASES[case.claim["claim_id"]] = case
    db.save(case)


def valid_date(text):
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            raise ValueError
        date.fromisoformat(text)
    except ValueError:
        raise HTTPException(422, "invalid_input : date au format AAAA-MM-JJ") from None


MAX_FILES = 12


def dangerous(data, ext):
    """Programme ou page déguisés. Un fichier simplement illisible est accepté : le moteur l'explique."""
    head = data[:4096].lstrip().lower()
    if data[:2] == b"MZ" or data[:4] == b"\x7fELF" or data[:4] == b"PK\x03\x04":
        return True
    if head.startswith((b"<!doctype html", b"<html", b"<script")):
        return True
    return ext == ".svg" and (b"<script" in data.lower() or b"javascript:" in data.lower())


async def store_files(claim_id, files):
    """Enregistre les fichiers sous un nom généré. Tout ou rien."""
    if len(files) > MAX_FILES:
        raise HTTPException(422, f"invalid_input : {MAX_FILES} fichiers au maximum")
    folder, paths = UPLOADS / claim_id, []
    try:
        for f in files:
            ext = Path(f.filename or "").suffix.lower()
            if ext == ".svg" and config.get("VERICLAIM_DEMO_SVG", "1") != "1":
                raise HTTPException(422, "SVG réservé au kit de démonstration ; déposez une photographie JPG/PNG/WebP.")
            if ext not in ingest.IMAGES | ingest.DOCS | ingest.AUDIO:
                raise HTTPException(422, f"invalid_input : type {ext or 'inconnu'} non accepté")
            data = await f.read(MAX_BYTES + 1)
            if dangerous(data, ext):
                raise HTTPException(422, "invalid_input : contenu de fichier refusé")
            if len(data) > MAX_BYTES:
                raise HTTPException(413, "invalid_input : fichier trop volumineux")
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / f"{uuid.uuid4().hex[:8]}{ext}"
            path.write_bytes(data)
            paths.append(str(path))
    except HTTPException:
        for p in paths:
            Path(p).unlink(missing_ok=True)
        raise
    return paths


def reused(claim_id, paths):
    """Vrai si une photo ou un document déposé a déjà servi dans un autre dossier."""
    others = [f for i, c in CASES.items() if i != claim_id
              for f in c.claim["files"] if str(f).startswith(str(UPLOADS))]
    return prints.seen_before(paths, others)


# ---------- Espace client ----------

async def prepare(request, policy_id, incident_date, incident_type, amount_eur, description, domain, files):
    """Contrôles communs aux deux façons de déposer un dossier."""
    valid_date(incident_date)
    if incident_date > (date.today() + timedelta(days=1)).isoformat():
        raise HTTPException(422, "La date du sinistre est dans le futur")
    claim_id = "CLM-" + uuid.uuid4().hex[:8].upper()
    if is_client(request) and not auth.policy_allowed(request.state.user["name"], policy_id):
        raise HTTPException(403, "Ce contrat appartient à un autre client.")
    paths = await store_files(claim_id, files)
    return {"claim_id": claim_id, "domain": domain, "policy_id": policy_id,
            "incident_date": incident_date, "incident_type": incident_type,
            "description": description, "amount_eur": amount_eur, "files": paths,
            "reused": reused(claim_id, paths),
            "owner": request.state.user["name"] if request.state.user else None}


@app.post("/claims", status_code=201)
async def create_claim(
        request: Request,
        policy_id: Annotated[str, Form(max_length=60)], incident_date: Annotated[str, Form()],
        incident_type: Annotated[Literal["collision", "mechanical_failure", "other"], Form()],
        amount_eur: Annotated[float, Form(ge=0, le=1_000_000)],
        description: Annotated[str, Form(max_length=5000)] = "",
        domain: Annotated[Literal["auto", "home", "liability", "health"], Form()] = "auto",
        files: Files = []):
    claim = await prepare(request, policy_id, incident_date, incident_type, amount_eur, description, domain, files)
    case = await process(claim, ingest.policies().get(policy_id))
    keep(case)
    return {"claim_id": claim["claim_id"]}


@app.post("/claims/live")
async def create_claim_live(
        request: Request,
        policy_id: Annotated[str, Form(max_length=60)], incident_date: Annotated[str, Form()],
        incident_type: Annotated[Literal["collision", "mechanical_failure", "other"], Form()],
        amount_eur: Annotated[float, Form(ge=0, le=1_000_000)],
        description: Annotated[str, Form(max_length=5000)] = "",
        domain: Annotated[Literal["auto", "home", "liability", "health"], Form()] = "auto",
        files: Files = []):
    """Même dépôt que POST /claims, mais chaque étape est envoyée à l'écran dès qu'elle avance (flux SSE)."""
    claim = await prepare(request, policy_id, incident_date, incident_type, amount_eur, description, domain, files)
    queue = asyncio.Queue()

    async def work():
        try:
            case = await process(claim, ingest.policies().get(policy_id), notify=queue.put_nowait)
            keep(case)
            d = case.decision
            queue.put_nowait({"type": "done", "claim_id": claim["claim_id"], "decision": d.decision, "route": d.route})
        except Exception as e:                      # le dossier n'est pas perdu en silence
            queue.put_nowait({"type": "error", "claim_id": claim["claim_id"], "detail": str(e)[:200]})

    task = asyncio.create_task(work())

    async def stream():
        yield f"data: {json.dumps({'type': 'start', 'claim_id': claim['claim_id']})}\n\n"
        while True:
            event = await queue.get()
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            if event["type"] in ("done", "error"):
                break
        await task

    return StreamingResponse(stream(), status_code=201, media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/claims/{claim_id}/documents")
async def add_documents(claim_id: str, files: Files):
    """Le client complète son dossier : la chaîne est relancée."""
    old = find(claim_id)
    paths = await store_files(claim_id, files)
    # Tous les devis sont conservés ; une divergence nécessite un examen.
    claim = {**old.claim, "files": paths + old.claim["files"],
             "reused": old.claim.get("reused", False) or reused(claim_id, paths)}
    case = await process(claim, old.policy)
    case.contested, case.client_docs = old.contested, old.client_docs + len(paths)
    if old.review and old.review["decision"] != "piece":
        case.review = old.review
    keep(case)
    return {"claim_id": claim_id}


@app.post("/claims/{claim_id}/contest")
def contest(claim_id: str):
    """Le client demande un réexamen : le dossier revient chez un humain."""
    case = find(claim_id)
    case.contested, case.review = True, None
    keep(case)
    return {"contested": True}


# ---------- Espace gestionnaire ----------

HIDDEN = ("files", "owner", "reused")


@app.get("/claims")
def list_claims(request: Request):
    mine = request.state.user["name"] if is_client(request) else None
    return [{"claim_id": i, "decision": c.decision.decision, "route": "human_review" if mine and c.decision.needs_human_review else c.decision.route}
            for i, c in CASES.items() if mine is None or c.claim.get("owner") == mine]


@app.get("/claims/{claim_id}")
def get_claim(claim_id: str, request: Request):
    """Tout ce que la page Dossiers affiche."""
    c = find(claim_id)
    data = {"claim": {k: v for k, v in c.claim.items() if k not in HIDDEN}, "policy": c.policy,
            "store": c.store, "decision": c.decision, "letter": c.letter, "runs": c.runs,
            "ms": c.ms, "review": c.review, "contested": c.contested,
            "client_docs": c.client_docs, "board": board.make(c), "requests": recovery.needed(c),
            "issues": [*dict.fromkeys(board.simple(i) for i in c.store.consistency.issues)]}
    return public_view(data) if is_client(request) else data


@app.get("/claims/{claim_id}/evidence-store")
def get_store(claim_id: str):
    return find(claim_id).store


@app.get("/claims/{claim_id}/decision")
def get_decision(claim_id: str):
    return find(claim_id).decision


@app.get("/claims/{claim_id}/letter")
def get_letter(claim_id: str, request: Request):
    c = find(claim_id)
    hide = is_client(request) and c.decision.decision == "undetermined"
    return {"letter": "" if hide else c.letter}


@app.get("/claims/{claim_id}/files/{number}")
def get_file(claim_id: str, number: int):
    files = find(claim_id).claim["files"]
    if not 0 <= number < len(files) or not Path(files[number]).exists():
        raise HTTPException(404, "Pièce introuvable")
    path = Path(files[number])
    # Un SVG déposé peut contenir du script : on interdit son exécution.
    return FileResponse(path, headers={"Content-Security-Policy": "sandbox",
                                       "X-Content-Type-Options": "nosniff"})


class Review(BaseModel):
    decision: Literal["covered", "not_covered", "piece", "escalate", "close"]
    reason: str
    citations: list[str] = []
    amount_eur: float | None = Field(None, gt=0)


@app.get("/reviews")
def reviews():
    final = ("covered", "not_covered", "close")
    return [{"claim_id": i, "route": c.decision.route} for i, c in CASES.items()
            if (c.decision.needs_human_review or c.contested)
            and not (c.review and c.review["decision"] in final)]


@app.post("/claims/{claim_id}/review")
def review(claim_id: str, body: Review):
    c = find(claim_id)
    if not body.reason.strip():
        raise HTTPException(422, "Motif obligatoire")
    unknown = [x for x in body.citations if not c.store.get(x)]
    if unknown:
        raise HTTPException(422, "citation_invalid : " + ", ".join(unknown))
    if body.decision in ("covered", "not_covered") and not body.citations:
        raise HTTPException(422, "Au moins une preuve est obligatoire")
    if body.decision == "covered" and body.amount_eur is None:
        raise HTTPException(422, "Montant obligatoire")
    c.review = {**body.model_dump(), "at": datetime.now(timezone.utc).isoformat()}
    keep(c)
    return c.review


# ---------- Tableau d'enquête et outils ----------

class Changes(BaseModel):
    incident_date: str | None = None
    incident_type: Literal["collision", "mechanical_failure"] | None = None
    amount_eur: float | None = Field(None, ge=0)
    estimate: Literal["keep", "none", "add"] = "keep"
    photo: Literal["keep", "none", "left"] = "keep"
    attack: Literal["fake", "inject"] | None = None


@app.post("/claims/{claim_id}/simulate")
async def run_simulation(claim_id: str, body: Changes):
    if body.incident_date:
        valid_date(body.incident_date)
    return await simulate.simulate(find(claim_id), body.model_dump())


@app.post("/claims/{claim_id}/perturb/{kind}")
async def run_perturbation(claim_id: str, kind: str):
    try:
        return await simulate.perturb(find(claim_id), kind)
    except KeyError:
        raise HTTPException(404, "Test inconnu") from None


@app.get("/claims/{claim_id}/similar")
def similar(claim_id: str):
    return assistant.similar(find(claim_id), CASES.values())


class Question(BaseModel):
    question: str = Field(max_length=500)


@app.post("/claims/{claim_id}/chat")
def chat(claim_id: str, body: Question):
    text, cites = assistant.answer(find(claim_id), body.question)
    return {"text": text, "citations": cites}


# ---------- Traçabilité des preuves ----------

@app.get("/claims/{claim_id}/trace")
def get_trace(claim_id: str):
    """Fiches de preuve, contrôles de l'arbitre et qualité du dossier."""
    return trace.make(find(claim_id))


@app.get("/claims/{claim_id}/quality")
def get_quality(claim_id: str):
    return quality.report(find(claim_id))


@app.get("/claims/{claim_id}/what-if")
async def what_if(claim_id: str):
    """Ce qui changerait la décision (gestionnaire seulement), et la demande de complément prête."""
    c = find(claim_id)
    return {**await counterfactual.explain(c), "message": recovery.message(c)}


@app.get("/evidence-lab")
def lab_tests():
    return evidence_lab.TESTS


class LabTarget(BaseModel):
    evidence_id: str | None = None


@app.post("/claims/{claim_id}/evidence-lab/{test}")
async def run_lab(claim_id: str, test: str, body: LabTarget | None = None):
    try:
        return await evidence_lab.run(find(claim_id), test, body.evidence_id if body else None)
    except KeyError:
        raise HTTPException(404, "Test inconnu") from None
    except ValueError as e:
        raise HTTPException(422, str(e)) from None


@app.post("/evidence-store/validate")
def validate_store(body: dict):
    """Contrôle un EvidenceStore avec le schéma officiel du hackathon."""
    errors = evidence.schema_errors(body)
    for n, e in enumerate(body.get("evidences") or []) if isinstance(
            body.get("evidences"), list) else []:
        errors += [f"evidences/{n} : {p}" for p in evidence.problems(e)
                   if "source_ref" not in p]
    return {"valid": not errors, "errors": errors}


@app.get("/ai")
def ai_status():
    """Modèles réellement installés sur ce poste."""
    return {"vision": vision.ready(), "audio": speech.ready(), "ocr": ocr.ready(),
            "semantic": semantic.ready(), "semantic_mode": semantic.choice(),
            "vision_calibration": vision.calibration(),
            "vision_weights_present": vision.MODEL.is_file()}


# ---------- Évaluation ----------

@app.post("/bench")
async def bench():
    return await simulate.bench()


@app.get("/rejected")
def rejected():
    if not citations.LOG.exists():
        return []
    return [json.loads(x) for x in citations.LOG.read_text(encoding="utf-8").splitlines()[-50:]]


@app.get("/metrics")
def metrics():
    path = ingest.ROOT / "results/metrics.json"
    if not path.exists():
        raise HTTPException(404, "Lancez d'abord : python -m evaluation.run_eval")
    out = ingest.read_json(path)
    for key, name in (("vision", "vision_metrics"), ("ablation", "ablation"), ("rag", "rag"),
                      ("ocr", "ocr"), ("fraude_reelle", "fraude_reelle")):
        f = ingest.ROOT / f"results/{name}.json"
        if f.exists():
            out[key] = ingest.read_json(f)
    f = ingest.ROOT / "models/vision_calibration.json"
    if f.exists():
        out["vision_seuil"] = ingest.read_json(f)
    return out


# En dernier : sert la maquette (frontend/index.html) à l'adresse /
app.mount("/", StaticFiles(directory=ingest.ROOT / "frontend", html=True))
