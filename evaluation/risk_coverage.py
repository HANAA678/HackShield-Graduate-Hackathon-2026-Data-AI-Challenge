"""Étude de seuils d'abstention additionnels (jamais de promotion automatique).
Réglage sur TUNE, puis application du seuil choisi sur le benchmark demandé.
Les scores sont des indicateurs heuristiques et non des probabilités calibrées.
"""
import argparse
import json
from pathlib import Path
from backend.config import ROOT
from evaluation.run_eval import TUNE, DATA, load_synthetic, run


def collect(roots):
    out = []
    for root in roots:
        for claim, policy, item in load_synthetic(root):
            case = run(claim, policy)
            d = case.decision
            # Seules les preuves citées comptent, en excluant les alias de clauses.
            scores = [e.confidence for e in case.store.evidences if e.evidence_id in d.citations]
            out.append((d.route, d.decision, min(scores, default=0), item['expect']))
    return out


def assess(rows, threshold):
    auto = [r for r in rows if r[0] == 'automatic' and r[2] >= threshold]
    wrong = sum(r[3]['route'] != 'automatic' or r[1] != r[3]['decision'] for r in auto)
    return {'threshold': threshold, 'n': len(rows), 'automatic': len(auto), 'errors': wrong,
            'coverage': len(auto)/len(rows) if rows else None,
            'risk': wrong/len(auto) if auto else None}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--test', type=Path, default=DATA)
    args = p.parse_args()
    tune = collect(TUNE)
    curve = [assess(tune, t/100) for t in range(0,101,5)]
    candidates = [r for r in curve if r['errors'] == 0 and r['automatic'] > 0]
    choice = max(candidates, key=lambda r: (r['automatic'], -r['threshold'])) if candidates else None
    out = {'validation': curve, 'selected': choice,
           'test': assess(collect([args.test]), choice['threshold']) if choice else None,
           'note': 'Simulation d’abstention supplémentaire, pas une modification des décisions du backend.'}
    (ROOT/'results/risk_coverage.json').write_text(json.dumps(out, indent=2, ensure_ascii=False), 'utf-8')
    print(json.dumps(out, indent=2, ensure_ascii=False))

if __name__ == '__main__':
    main()
