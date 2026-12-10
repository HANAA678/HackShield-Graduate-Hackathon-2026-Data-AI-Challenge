"""Les états d'erreur de ARCHITECTURE.md (needs_human_review est une route, pas une exception)."""


class AgentError(Exception):
    state = "extraction_failed"
    retry = False


class InvalidInput(AgentError):
    state = "invalid_input"


class LowQuality(AgentError):
    state = "low_quality"


class ExtractionFailed(AgentError):
    state = "extraction_failed"


class Unavailable(AgentError):
    """Panne passagère (débit limité, modèle indisponible) : on réessaie."""
    state = "extraction_failed"
    retry = True


class BlindViolation(AgentError):
    """L'arbitre a tenté de lire autre chose que l'EvidenceStore."""
    state = "needs_human_review"


class CitationInvalid(AgentError):
    state = "citation_invalid"
