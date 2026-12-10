"""Étape 1 : charger, normaliser et valider un dossier."""
import json
import math
from datetime import date
from pathlib import Path
from .errors import InvalidInput

ROOT = Path(__file__).resolve().parent.parent
SYN = ROOT / "data/synthetic-dataset"
SAMPLE = ROOT / "data/sample-claim"
CONTRACT = SYN / "contracts/auto-policy-synthetic.md"
IMAGES = {".svg", ".jpg", ".jpeg", ".png", ".webp"}
DOCS = {".txt", ".pdf"}
AUDIO = {".mp3", ".wav", ".m4a", ".ogg"}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def policies():
    return {p["policy_id"]: p for p in read_json(SYN / "policies.json")}


def normalize(raw, base, policy=None, origin="formulaire"):
    """Un seul format interne pour claims.json et sample-claim/claim.json."""
    inc = raw["incident"]
    files = [a["path"] if isinstance(a, dict) else a for a in raw.get("attachments", [])]
    if policy is None and "policy" in raw:
        p = raw["policy"]
        policy = {"policy_id": p["policy_id"], "coverage": ["collision_damage"],
                  "deductible_eur": p["deductible_eur"]}
    claim = {
        "claim_id": raw["claim_id"], "domain": raw.get("domain", "auto"),
        "policy_id": raw.get("policy_id") or (policy or {}).get("policy_id"),
        "incident_date": inc["date"], "incident_type": inc.get("type", "collision"),
        "description": inc.get("description", ""),
        "amount_eur": raw.get("estimated_amount_eur", inc.get("estimated_amount_eur")),
        "origin": origin,
        "files": [str((Path(base) / f).resolve()) for f in files],
    }
    return claim, policy


def load_official():
    pol = policies()
    out = [normalize(r, SYN, pol.get(r["policy_id"]), f"claims.json#/{n}")
           for n, r in enumerate(read_json(SYN / "claims.json"))]
    out.append(normalize(read_json(SAMPLE / "claim.json"), SAMPLE, origin="claim.json#"))
    return out


def files_of(claim, kinds):
    return [Path(f) for f in claim["files"] if Path(f).suffix.lower() in kinds]


def validate(claim, policy):
    """Retourne la liste des problèmes. Bloquant seulement si le dossier est inexploitable."""
    for key in ("claim_id", "incident_date", "incident_type", "amount_eur"):
        if claim.get(key) in (None, ""):
            raise InvalidInput(f"Champ obligatoire absent : {key}")
    try:
        date.fromisoformat(claim["incident_date"])
    except (TypeError, ValueError):
        raise InvalidInput("Date du sinistre invalide") from None
    if (type(claim["amount_eur"]) not in (int, float) or not math.isfinite(claim["amount_eur"])
            or claim["amount_eur"] < 0):
        raise InvalidInput("Montant déclaré invalide")
    issues = []
    for f in claim["files"]:
        if Path(f).suffix.lower() not in IMAGES | DOCS | AUDIO:
            issues.append(f"Type de fichier non supporté : {Path(f).name}")
        elif not Path(f).exists():
            issues.append(f"Fichier introuvable : {Path(f).name}")
    if policy is None:
        issues.append("Police inconnue")
    if not files_of(claim, DOCS):
        issues.append("Devis absent")
    return issues


def classify(claim):
    """Base déterministe. Remplaçable par facebook/bart-large-mnli."""
    return claim["domain"]
