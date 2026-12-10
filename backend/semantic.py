"""Recherche de clauses par le sens, facultative (embeddings multilingues, en local).

Active d'office quand sentence-transformers est installé et le modèle déjà téléchargé
(`python -m tools.check_ia` s'en charge). Elle AJOUTE des clauses à celles de la recherche par mots, elle n'en retire jamais : elle ne
peut donc pas faire perdre une clause utile."""
import importlib.util
from functools import lru_cache
from . import config

MODELS = {"minilm": ("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", "", ""),
          "e5": ("intfloat/multilingual-e5-small", "query: ", "passage: ")}


DEFAULT = "minilm"


@lru_cache(maxsize=2)
def downloaded(name):
    """Vrai si le modèle est déjà sur ce poste : on ne télécharge jamais pendant l'examen d'un dossier."""
    try:
        from huggingface_hub import try_to_load_from_cache
        return isinstance(try_to_load_from_cache(MODELS[name][0], "config.json"), str)
    except Exception:
        return False


def choice():
    """Réglage de .env (minilm, e5, ou 0 pour couper) ; sinon MiniLM dès qu'il est sur le poste."""
    asked = config.get("VERICLAIM_SEMANTIC").lower()
    if not asked and importlib.util.find_spec("sentence_transformers") and downloaded(DEFAULT):
        return DEFAULT
    return asked


def ready(name=None):
    return (name or choice()) in MODELS and importlib.util.find_spec("sentence_transformers") is not None


@lru_cache(maxsize=2)
def load(name):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODELS[name][0])


@lru_cache(maxsize=512)
def encode(name, text):
    return tuple(load(name).encode(text, normalize_embeddings=True))


def scores(question, docs, name=None):
    """Ressemblance de sens entre la question et chaque clause."""
    name = name or choice()
    _, q, p = MODELS[name]
    a = encode(name, q + question)
    return [sum(x * y for x, y in zip(a, encode(name, p + d["title"] + ". " + d["text"]))) for d in docs]
