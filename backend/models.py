"""Formats d'échange. EvidenceStore suit contracts/evidence-store.schema.json."""
from typing import Literal
from pydantic import BaseModel, Field


class Evidence(BaseModel):
    evidence_id: str = Field(pattern=r"^ev-[a-z0-9-]+$")
    source_type: Literal["form", "image", "pdf", "audio", "contract"]
    source_ref: str = ""
    claim: str
    confidence: float = Field(ge=0, le=1)
    attributes: dict = {}
    # Origine de la preuve (méthode, page, extrait...). Jamais exportée dans l'EvidenceStore :
    # elle va dans EvidenceAudit, pour que l'arbitre ne la voie pas.
    trace: dict = Field(default_factory=dict, exclude=True, repr=False)


class Fraud(BaseModel):
    score: float = Field(0, ge=0, le=1)
    signals: list[str] = []
    assessed: bool = False          # False : score inconnu (le schéma impose un nombre)


class Consistency(BaseModel):
    status: Literal["consistent", "ambiguous", "inconsistent"] = "consistent"
    issues: list[str] = []


class EvidenceStore(BaseModel):
    claim_id: str
    domain: Literal["auto"] = "auto"
    evidences: list[Evidence] = []
    fraud: Fraud = Fraud()
    consistency: Consistency = Consistency()

    def get(self, evidence_id):
        return next((e for e in self.evidences if e.evidence_id == evidence_id), None)

    def of(self, source_type):
        return [e for e in self.evidences if e.source_type == source_type]


class Decision(BaseModel):
    claim_id: str
    decision: Literal["covered", "not_covered", "undetermined"]
    route: Literal["automatic", "human_review", "fraud_review"]
    fraud_score: float | None = None
    fraud_signals: list[str] = []
    eligible_amount_eur: float | None = None
    citations: list[str]
    confidence: float = Field(ge=0, le=1)
    needs_human_review: bool
    explanation: str


class AgentRun(BaseModel):
    agent: str
    status: str                     # ok, skipped, ou un des 5 états d'erreur
    detail: str = ""
    attempts: int = 1
    ms: float = 0


class EvidenceAudit(BaseModel):
    """Fiche d'identité d'une preuve. Un champ inconnu reste à None : rien n'est inventé."""
    agent: str
    method: str | None = None
    document: str | None = None
    sha256: str | None = None       # empreinte du document ou des données lues
    page: int | None = None
    excerpt: str | None = None
    zone: list[float] | None = None # coordonnées dans l'image, si un modèle les fournit
    model_version: str | None = None
    retrieval_mode: str | None = None
    retrieval_score: float | None = None
    retrieval_rank: int | None = None
    extracted_at: str
    run_id: str


class RejectedEvidence(BaseModel):
    evidence_id: str
    agent: str
    reasons: list[str]
    at: str


class Case(BaseModel):
    """État complet d'un dossier, rendu par l'API."""
    claim: dict
    policy: dict | None = None
    store: EvidenceStore
    decision: Decision
    letter: str
    run_id: str = ""
    # validated : décision contrôlée ; rejected : arbitre rejeté ; no_evidence : rien à juger
    status: Literal["validated", "rejected", "no_evidence"] = "validated"
    audit: dict[str, EvidenceAudit] = {}
    rejected: list[RejectedEvidence] = []
    attempts: list[dict] = []       # tentatives de l'arbitre et contrôles à trois niveaux
    states: list[str] = []          # états officiels rencontrés
    runs: list[AgentRun] = []
    errors: list[str] = []
    ms: float = 0
    review: dict | None = None      # décision du gestionnaire
    contested: bool = False         # le client demande un réexamen
    client_docs: int = 0            # pièces ajoutées après le dépôt
