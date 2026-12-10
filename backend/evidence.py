"""Gestion des preuves : construction, contrôle et scellement de l'EvidenceStore.

Un agent propose, le registre dispose. Aucune preuve n'entre dans l'EvidenceStore sans passer
par `EvidenceRegistry.add`, et aucun EvidenceStore ne part chez l'arbitre sans `seal`, qui
applique le schéma JSON officiel du hackathon (contracts/, jamais modifié)."""
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from jsonschema import Draft202012Validator
from pydantic import ValidationError
from .errors import ExtractionFailed
from .ingest import ROOT
from .models import (Consistency, Evidence, EvidenceAudit, EvidenceStore, Fraud,
                     RejectedEvidence)

SCHEMA = ROOT / "contracts/evidence-store.schema.json"
SOURCES = ("form", "image", "pdf", "audio", "contract")
REQUIRED = ("evidence_id", "source_type", "source_ref", "claim", "confidence")


class EvidenceRejected(ValueError):
    """Preuve refusée. `reasons` explique pourquoi, en français."""

    def __init__(self, reasons):
        self.reasons = list(reasons)
        super().__init__(" ".join(self.reasons))


class StoreInvalid(ExtractionFailed):
    """EvidenceStore non conforme au schéma officiel."""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sha256_data(data):
    """Empreinte de données structurées, indépendante de l'ordre des champs."""
    text = json.dumps(data, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(text.encode()).hexdigest()


@lru_cache(maxsize=1)
def validator():
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def schema_errors(data):
    """Écarts entre `data` et le schéma officiel. Liste vide : conforme."""
    return [f"{'/'.join(map(str, e.absolute_path)) or 'racine'} : {e.message}"
            for e in sorted(validator().iter_errors(data), key=lambda e: list(map(str, e.path)))]


def problems(raw):
    """Contrôle une preuve et décrit chaque défaut. Liste vide : preuve recevable."""
    if not isinstance(raw, dict):
        return ["La preuve doit être un objet."]
    out = [f"Champ obligatoire absent : {k}." for k in REQUIRED if raw.get(k) in (None, "")]
    ident, conf = raw.get("evidence_id"), raw.get("confidence")
    if ident and not (isinstance(ident, str) and re.fullmatch(r"ev-[a-z0-9-]+", ident)):
        out.append(f"Identifiant invalide : {ident!r}. Format attendu : ev-minuscules-et-chiffres.")
    if raw.get("source_type") and raw["source_type"] not in SOURCES:
        out.append(f"Type de source inconnu : {raw['source_type']!r}.")
    for k in ("claim", "source_ref"):
        if raw.get(k) and not (isinstance(raw[k], str) and raw[k].strip()):
            out.append(f"{k} doit être un texte non vide.")
    if conf is not None:
        if isinstance(conf, bool) or not isinstance(conf, (int, float)):
            out.append(f"Confiance non numérique : {conf!r}.")
        elif not math.isfinite(conf) or not 0 <= conf <= 1:
            out.append(f"Confiance hors limites : {conf}. Valeur attendue entre 0 et 1.")
    if not isinstance(raw.get("attributes", {}), dict):
        out.append("attributes doit être un objet.")
    else:
        try:
            json.dumps(raw.get("attributes", {}), allow_nan=False)
        except (TypeError, ValueError):
            out.append("attributes contient une valeur impossible à écrire en JSON.")
    return out


class EvidenceRegistry:
    """Registre de preuves d'un dossier, pour une exécution donnée."""

    def __init__(self, claim_id, run_id=""):
        self.claim_id, self.run_id = claim_id, run_id
        self.items, self.audit, self.rejected, self.ambiguous = {}, {}, [], set()

    # ----- Écriture -----

    def add(self, raw, agent="inconnu"):
        """Ajoute une preuve, ou lève EvidenceRejected."""
        trace = raw.trace if isinstance(raw, Evidence) else {}
        data = raw.model_dump() if isinstance(raw, Evidence) else raw
        if isinstance(data, dict) and "trace" in data:
            trace, data = data["trace"], {k: v for k, v in data.items() if k != "trace"}
        bad = problems(data)
        if bad:
            raise EvidenceRejected(bad)
        ident = data["evidence_id"]
        if ident in self.ambiguous:
            raise EvidenceRejected([f"Identifiant ambigu, déjà rejeté : {ident}."])
        if ident in self.items:
            if self.items[ident].model_dump() == Evidence(**data).model_dump():
                raise EvidenceRejected([f"Doublon identique : {ident}. La première est gardée."])
            # Deux contenus pour un même identifiant : impossible de savoir lequel est vrai.
            first = self.audit.pop(ident)
            del self.items[ident]
            self.ambiguous.add(ident)
            why = f"Identifiant dupliqué avec un contenu différent : {ident}. Les deux sont rejetées."
            self._reject(ident, first.agent, [why])
            raise EvidenceRejected([why])
        try:
            item = Evidence(**data)
        except ValidationError as e:
            raise EvidenceRejected([x["msg"] for x in e.errors()]) from e
        known = EvidenceAudit.model_fields.keys() - {"agent", "extracted_at", "run_id"}
        self.audit[ident] = EvidenceAudit(agent=agent, extracted_at=now(), run_id=self.run_id,
                                          **{k: v for k, v in trace.items() if k in known})
        self.items[ident] = item
        return item

    def collect(self, raws, agent):
        """Ajoute ce qui est recevable ; garde la trace des refus. Retourne les refus."""
        before = len(self.rejected)
        for raw in raws:
            try:
                self.add(raw, agent)
            except EvidenceRejected as e:
                ident = raw.evidence_id if isinstance(raw, Evidence) else (
                    raw.get("evidence_id") if isinstance(raw, dict) else None)
                self._reject(ident, agent, e.reasons)
        return self.rejected[before:]

    def _reject(self, ident, agent, reasons):
        self.rejected.append(RejectedEvidence(evidence_id=str(ident or "sans identifiant"),
                                              agent=agent, reasons=reasons, at=now()))

    # ----- Lecture -----

    def get(self, evidence_id):
        return self.items.get(evidence_id)

    def by_source(self, source_type):
        return [e for e in self.items.values() if e.source_type == source_type]

    def __len__(self):
        return len(self.items)

    # ----- Scellement -----

    def store(self, fraud=None, consistency=None):
        return EvidenceStore(claim_id=self.claim_id, evidences=list(self.items.values()),
                             fraud=fraud or Fraud(), consistency=consistency or Consistency())

    def seal(self, fraud=None, consistency=None):
        """EvidenceStore conforme au schéma officiel, copié, ou StoreInvalid."""
        store = self.store(fraud, consistency).model_copy(deep=True)
        check(store)
        return store


def check(store):
    """Contrôle complet d'un EvidenceStore : schéma officiel puis unicité des identifiants."""
    data = store.model_dump(mode="json")
    errors = schema_errors(data)
    ids = [e["evidence_id"] for e in data["evidences"]]
    errors += [f"Identifiant en double : {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    if errors:
        raise StoreInvalid("EvidenceStore non conforme : " + " ; ".join(errors))


def dumps(store):
    check(store)
    return store.model_dump_json(indent=2)


def loads(text):
    """Relit un EvidenceStore. Refuse un JSON illisible ou non conforme."""
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError) as e:
        raise StoreInvalid(f"JSON illisible : {e}") from e
    errors = schema_errors(data)
    if errors:
        raise StoreInvalid("EvidenceStore non conforme : " + " ; ".join(errors))
    store = EvidenceStore(**data)
    check(store)
    return store


def blind_view(store):
    """Ce que l'arbitre reçoit : les preuves, sans nom de fichier ni origine."""
    view = EvidenceStore(
        claim_id=store.claim_id, domain=store.domain, fraud=store.fraud.model_copy(deep=True),
        consistency=store.consistency.model_copy(deep=True),
        evidences=[Evidence(**{**e.model_dump(), "source_ref": "masqué"}) for e in store.evidences])
    check(view)
    return view
