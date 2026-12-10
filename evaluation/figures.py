"""Courbes et comparaison avec l'apprentissage automatique : python -m evaluation.figures

Nécessite : pip install -r requirements-eval.txt. Ne sert qu'à l'évaluation, jamais à décider."""
import json
from datetime import date
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix, precision_recall_curve,
                             precision_recall_fscore_support, roc_auc_score, roc_curve)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from backend import ingest
from backend.agents.audit import contradictions, value
from backend.agents.fraud import BASE, THRESHOLD
from evaluation import run_eval

OUT = ingest.ROOT / "results/figures"
NAVY, RED, GREY = "#00008f", "#d3121a", "#8a8fae"


def features(case):
    s = case.store
    est, amount = (value(s, "ev-pdf-estimate-amount", "amount_eur"), value(s, "ev-form-amount", "amount_eur"))
    d, e = (value(s, "ev-form-incident-date", "incident_date"),
            value(s, "ev-pdf-estimate-amount", "estimate_date"))
    gap = (date.fromisoformat(e) - date.fromisoformat(d)).days if d and e else 0
    return [amount / max(est, 1) if est and amount else 1, gap, float(est is None), amount or 0,
            float(value(s, "ev-form-incident-type", "incident_type") == "collision"),
            float(any(c["kind"] == "zone" for c in contradictions(s)))]


def load(roots):
    cases = [(run_eval.run(c, p), x) for r in roots for c, p, x in run_eval.load_synthetic(r)]
    return ([features(c) for c, _ in cases], [x["expect"]["route"] == "fraud_review" for _, x in cases],
            [c.decision.fraud_score or BASE for c, _ in cases], cases)


def line(name, y, score, cut):
    p, r, f, _ = precision_recall_fscore_support(y, [s >= cut for s in score], average="binary",
                                                 zero_division=0)
    return {"method": name, "precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3),
            "roc_auc": round(roc_auc_score(y, score), 3),
            "average_precision": round(average_precision_score(y, score), 3)}


def risk():
    """Automatisation contre risque : une version plus automatique se trompe-t-elle plus ?"""
    f = ingest.ROOT / "results/ablation.json"
    if not f.exists():
        return
    abl = json.loads(f.read_text("utf-8"))
    n, fig = abl["dossiers"], plt.figure(figsize=(8, 4.4))
    done = {}
    for name, v in abl["resultats"].items():
        if name == "Arbitre fautif, avec contrôle":
            continue
        x, y = 100 * v["automatiques"] / n, 100 * v["graves"] / max(1, v["automatiques"])
        done.setdefault((round(x, 1), round(y, 1)), []).append(name)
    for (x, y), names in done.items():
        good = "Système complet" in names
        plt.scatter(x, y, s=110 if good else 55, color=RED if good else NAVY, zorder=3)
        right = x > 70
        plt.annotate("\n".join(names), (x, y), (-12 if right else 12, 0), textcoords="offset points", fontsize=9,
                     ha="right" if right else "left", fontweight="bold" if good else "normal",
                     va="center")
    plt.xlabel("Dossiers décidés automatiquement (%)")
    plt.ylabel("Décisions automatiques à tort (%)")
    plt.xlim(0, 100)
    plt.ylim(-2, None)
    plt.title("Automatisation et risque")
    fig.tight_layout()
    fig.savefig(OUT / "risque.png", dpi=150)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    x0, y0, _, _ = load(run_eval.TUNE)
    x1, y1, rules, cases = load([run_eval.DATA])
    scores = {"Règles": rules}
    for name, model in (("Régression logistique", make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))),
                        ("Gradient boosting", GradientBoostingClassifier(random_state=0))):
        scores[name] = list(model.fit(x0, y0).predict_proba(x1)[:, 1])
    table = [line(k, y1, v, THRESHOLD if k == "Règles" else .5) for k, v in scores.items()]
    (ingest.ROOT / "results/fraude_ml.json").write_text(json.dumps({
        "train": len(y0), "test": len(y1), "fraud_in_test": sum(y1), "models": table,
        "limite": "Les étiquettes viennent de la clause C-04, donc de critères proches des règles et "
                  "des variables. La comparaison ne dit rien de vraies fraudes."},
        indent=2, ensure_ascii=False), "utf-8")
    colors = dict(zip(scores, (RED, GREY, NAVY)))
    fig, (a, b) = plt.subplots(1, 2, figsize=(9, 4))
    for (k, v), row in zip(scores.items(), table):
        fpr, tpr, _ = roc_curve(y1, v)
        p, r, _ = precision_recall_curve(y1, v)
        a.plot(fpr, tpr, color=colors[k], label=f"{k} ({row['roc_auc']:.2f})".replace(".", ","))
        b.plot(r, p, color=colors[k], label=f"{k} ({row['average_precision']:.2f})".replace(".", ","))
    a.plot([0, 1], [0, 1], ":", color="#bbb")
    a.set(title="Courbe ROC (aire)", xlabel="Taux de fausses alertes", ylabel="Fraudes trouvées")
    b.set(title="Précision et rappel (précision moyenne)", xlabel="Rappel", ylabel="Précision", ylim=(0, 1.05))
    a.legend(frameon=False, loc="lower right"); b.legend(frameon=False, loc="lower left")
    fig.tight_layout(); fig.savefig(OUT / "fraude_courbes.png", dpi=150); plt.close(fig)
    names = {"covered": "Pris en charge", "not_covered": "Non couvert", "undetermined": "Indéterminé"}
    routes = {"automatic": "Automatique", "human_review": "Revue humaine", "fraud_review": "Revue fraude"}
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.9))
    for ax, key, lab, title in ((axes[0], "decision", names, "Décision"), (axes[1], "route", routes, "Orientation")):
        m = confusion_matrix([x["expect"][key] for _, x in cases], [getattr(c.decision, key) for c, _ in cases],
                             labels=list(lab))
        ax.imshow(m, cmap="Blues")
        for i in range(3):
            for j in range(3):
                ax.text(j, i, m[i][j], ha="center", va="center", color="white" if m[i][j] > m.max() / 2 else "black")
        ax.set_xticks(range(3), lab.values(), fontsize=8); ax.set_yticks(range(3), lab.values(), fontsize=8)
        ax.set(title=title, xlabel="Obtenu", ylabel="Attendu")
    fig.tight_layout(); fig.savefig(OUT / "confusion.png", dpi=150); plt.close(fig)
    risk()
    for t in table:
        print(t)


if __name__ == "__main__":
    main()
