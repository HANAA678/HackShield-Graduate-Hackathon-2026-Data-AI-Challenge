"""Mesure la recherche de clauses : python -m evaluation.rag_eval"""
import json
from backend import ingest, rag, semantic
from backend.agents import contract
from evaluation.rag import contracts as c


def score(sets, mode):
    ranks = []
    for docs, questions in sets:
        for q, good in questions:
            ids = [d["id"] for _, d in rag.search(q, docs, len(docs), mode)]
            ranks.append(ids.index(good) + 1)
    n = len(ranks)
    return {"questions": n, "precision_at_1": round(sum(r == 1 for r in ranks) / n, 3),
            "recall_at_3": round(sum(r <= 3 for r in ranks) / n, 3),
            "mrr": round(sum(1 / r for r in ranks) / n, 3)}


def measure():
    tune = [(contract.clauses(), c.OFF), (c.docs(c.A), c.QA)]
    test = [(c.docs(c.B), c.QB), (c.docs(c.D), c.QD)]
    modes = ["bm25", "hybrid", "full"]
    for m in semantic.MODELS:
        try:
            if semantic.ready(m):
                semantic.encode(m, "essai")
                modes += [m, m + "+mots"]
        except Exception:  # modèle non téléchargé : on mesure le reste
            print(f"Modèle {m} indisponible, non mesuré.")
    return {"note": "Une seule clause juste par question : precision@3 vaut au plus 1/3.",
            "reglage": {m: score(tune, m) for m in modes},
            "test": {m: score(test, m) for m in modes}}


if __name__ == "__main__":
    out = measure()
    (ingest.ROOT / "results/rag.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), "utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))
