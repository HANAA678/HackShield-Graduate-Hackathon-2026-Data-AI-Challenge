"""Cherche des fuites entre le réglage et le test : python -m evaluation.leakage

Compare les textes libres (récits et légendes de photos) du test à ceux de tous les jeux de réglage,
puis les dossiers entiers. Résultat : results/fuites.json."""
import json
import re
from difflib import SequenceMatcher
from backend import ingest, reading
from evaluation.run_eval import DATA, TUNE

NEAR = 0.85


def texts(root):
    """({récits et légendes}, {empreintes de dossiers entiers})"""
    free, whole = set(), set()
    for c in ingest.read_json(root / "cases.json")["cases"]:
        story, files = reading.plain(c["claim"]["description"]).strip(), []
        for f in sorted((root / "files" / c["claim_id"]).glob("*")):
            if f.suffix == ".svg":
                m = re.search(r"<desc[^>]*>(.*?)</desc>", f.read_text("utf-8"), re.S)
                if m:
                    free.add(reading.plain(m.group(1)).strip())
            files.append(f.read_bytes())
        if story:
            free.add(story)
        k = c["claim"]
        whole.add((story, k["incident_date"], k["amount_eur"], k["policy_id"], tuple(files)))
    return free, whole


def main():
    test, cases = texts(DATA)
    tune, old = set(), set()
    for root in TUNE:
        a, b = texts(root)
        tune |= a
        old |= b
    same = sorted(test & tune)
    near = sorted(t for t in test - tune
                  if any(SequenceMatcher(None, t, o).ratio() >= NEAR for o in tune))
    risky, clean, good = set(same) | set(near), 0, 0
    wrong = {e["claim_id"] for e in ingest.read_json(ingest.ROOT / "results/metrics.json")["synthetic"]["errors"]}
    for c in ingest.read_json(DATA / "cases.json")["cases"]:
        seen = {reading.plain(c["claim"]["description"]).strip()}
        for f in (DATA / "files" / c["claim_id"]).glob("*.svg"):
            seen |= {reading.plain(x).strip() for x in re.findall(r"<desc[^>]*>(.*?)</desc>", f.read_text("utf-8"), re.S)}
        if not seen & risky:
            clean += 1
            good += c["claim_id"] not in wrong
    out = {"dossiers_sans_phrase_commune": clean, "justes_sans_phrase_commune": good, "phrases_test": len(test), "phrases_reglage": len(tune), "phrases_identiques": len(same),
           "phrases_tres_proches": len(near), "dossiers_identiques": len(cases & old),
           "seuil_ressemblance": NEAR, "identiques": same, "tres_proches": near}
    (ingest.ROOT / "results/fuites.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), "utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
