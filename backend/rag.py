"""Recherche de clauses : BM25 (mots) + n-grammes de caractères (formes proches) + réordonnancement.

Ce ne sont pas des embeddings : aucun modèle de langage n'est utilisé. Les n-grammes rapprochent
« rayure » de « rayures », pas « auto » de « véhicule ». Un petit glossaire relie le français du
dossier à l'anglais du contrat officiel."""
import math
import re
from collections import Counter
from .lexical import BM25Plus
from . import semantic
from .reading import plain

STOP = set("le la les de du des un une et ou a au aux en est sont par pour que qui dans sur avec ce "
           "cette il elle je mon ma mes si ne pas the of is are and or to in by for an it be my "
           "quand quel quelle quoi quelles dois doit etre ai se son sa".split())
GLOSSARY = {
    "choc": "collision damage", "accident": "collision incident", "collision": "collision damage",
    "percute": "collision", "panne": "mechanical failure", "moteur": "mechanical failure engine",
    "franchise": "deductible", "devis": "repair estimate", "garantie": "coverage covered",
    "couvert": "covered", "couverte": "covered", "exclu": "excluded", "exclusion": "excluded",
    "manque": "missing evidence", "manquant": "missing evidence", "preuve": "evidence",
    "justificatif": "evidence", "fraude": "fraud review", "contradiction": "material contradictions",
    "contradictions": "material contradictions", "indemnite": "eligible amount deductible",
    "montant": "amount", "date": "dates", "dommage": "damage", "photo": "evidence damage",
}


def words(text, expand=False):
    out = [w for w in re.findall(r"[a-z]+", plain(text)) if w not in STOP and len(w) > 1]
    if expand:
        out += [e for w in out for e in GLOSSARY.get(w, "").split()]
    return out


def grams(tokens, n=4):
    text = " " + " ".join(tokens) + " "
    return Counter(text[i:i + n] for i in range(len(text) - n + 1))


def cosine(a, b):
    top = sum(v * b.get(k, 0) for k, v in a.items())
    size = math.sqrt(sum(v * v for v in a.values()) * sum(v * v for v in b.values()))
    return top / size if size else 0.0


def ranks(scores):
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    return {i: r for r, i in enumerate(order)}


def search(question, docs, k=3, mode="full"):
    """[(score, clause)]. mode : bm25, hybrid, full (hybride + réordonnancement), ou minilm / e5 /
    minilm+mots / e5+mots (recherche par le sens, seule ou fusionnée avec BM25 par RRF)."""
    if not docs or k <= 0:
        return []
    name, _, mixed = mode.partition("+")
    if name in semantic.MODELS:
        near = semantic.scores(question, docs, name)
        if mixed:
            a, b = ranks(near), ranks(list(BM25Plus([words(d["title"] + " " + d["text"]) for d in docs])
                                           .get_scores(words(question, expand=True))))
            near = [1 / (60 + a[i]) + 1 / (60 + b[i]) for i in range(len(docs))]
        return sorted(zip(near, docs), key=lambda x: -x[0])[:k]
    q = words(question, expand=mode != "bm25")
    tokens = [words(d["title"] + " " + d["text"]) for d in docs]
    lexical = list(BM25Plus(tokens).get_scores(q))
    if mode == "bm25":
        scores = lexical
    else:
        g = grams(q)
        close = [cosine(g, grams(t)) for t in tokens]
        a, b = ranks(lexical), ranks(close)
        scores = [1 / (60 + a[i]) + 1 / (60 + b[i]) for i in range(len(docs))]   # fusion RRF
        if mode == "full":
            # Réordonnancement : le titre d'une clause dit son sujet, il compte davantage.
            stems = {w[:5] for w in q}
            scores = [s + 0.01 * len(stems & {w[:5] for w in words(d["title"])}) / max(1, len(set(words(d["title"]))))
                      for s, d in zip(scores, docs)]
    return sorted(zip(scores, docs), key=lambda x: -x[0])[:k]
