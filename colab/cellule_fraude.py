# À coller dans une NOUVELLE cellule Colab. Étude de fraude complète sur 15 420 dossiers publics (CC0).
# Environ 15 à 30 minutes. À la fin : fraude_resultats.zip
import subprocess, sys, json, shutil, warnings
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "kagglehub", "xgboost", "lightgbm", "catboost", "shap"], check=True)
warnings.filterwarnings("ignore")
from pathlib import Path
import kagglehub, joblib, shap
import matplotlib.pyplot as plt
import numpy as np, pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder, OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier

OUT = Path("/content/fraude"); shutil.rmtree(OUT, ignore_errors=True); FIG = OUT / "results/figures"; FIG.mkdir(parents=True)
d = pd.read_csv(next(Path(kagglehub.dataset_download("shivamb/vehicle-claim-fraud-detection")).rglob("*.csv")))
y = d["FraudFound_P"].astype(int)
IDS = [c for c in ("FraudFound_P", "PolicyNumber", "RepNumber") if c in d]          # les identifiants feraient tricher
SENSITIVE = [c for c in ("Age", "AgeOfPolicyHolder", "Sex", "MaritalStatus") if c in d]   # exclus par équité
NAVY, RED, GREY = "#00008f", "#d3121a", "#8a8fae"

# 1. Exploration
fig, ax = plt.subplots(1, 3, figsize=(14, 4))
ax[0].bar(["Honnête", "Fraude"], [(y == 0).sum(), (y == 1).sum()], color=[GREY, RED]); ax[0].set_title(f"Classes : {100*y.mean():.1f} % de fraudes")
for a, c in zip(ax[1:], [c for c in ("Fault", "BasePolicy", "VehicleCategory") if c in d][:2]):
    g = d.groupby(c)["FraudFound_P"].mean().sort_values() * 100
    a.barh(g.index.astype(str), g.values, color=NAVY); a.set_title(f"Taux de fraude par {c} (%)")
plt.tight_layout(); plt.savefig(FIG / "fraude_eda.png", dpi=140); plt.show()
audit = {"lignes": len(d), "doublons_hors_identifiants": int(d.drop(columns=IDS).duplicated().sum()), "valeurs_manquantes": int(d.isna().sum().sum()),
         "taux_fraude_par_sexe": {str(k): round(float(v), 4) for k, v in d.groupby("Sex")["FraudFound_P"].mean().items()} if "Sex" in d else {}}
print("AUDIT", audit)

# 2. Découpage 70 / 15 / 15 stratifié, graine 42
idx_tv, idx_t = train_test_split(d.index, test_size=.15, random_state=42, stratify=y)
idx_a, idx_v = train_test_split(idx_tv, test_size=.1765, random_state=42, stratify=y[idx_tv])
w = float((y[idx_a] == 0).sum() / (y[idx_a] == 1).sum())                             # poids contre le déséquilibre
MODELS = {
    "Régression logistique": (LogisticRegression(max_iter=3000, class_weight="balanced"), {"m__C": [.01, .05, .2, 1, 5]}, "hot"),
    "Random Forest": (RandomForestClassifier(class_weight="balanced", random_state=0, n_jobs=-1), {"m__n_estimators": [300], "m__min_samples_leaf": [2, 5, 10], "m__max_depth": [8, 14, None], "m__max_features": ["sqrt", .4]}, "ord"),
    "XGBoost": (XGBClassifier(random_state=0, eval_metric="aucpr", n_jobs=-1), {"m__n_estimators": [200, 400], "m__max_depth": [3, 4, 6], "m__learning_rate": [.03, .06, .1], "m__subsample": [.8, 1], "m__colsample_bytree": [.6, .9], "m__scale_pos_weight": [1, w ** .5, w]}, "ord"),
    "LightGBM": (LGBMClassifier(random_state=0, verbose=-1, n_jobs=-1), {"m__n_estimators": [200, 400], "m__num_leaves": [8, 15, 31], "m__learning_rate": [.03, .06, .1], "m__min_child_samples": [10, 30], "m__scale_pos_weight": [1, w ** .5, w]}, "ord"),
    "CatBoost": (CatBoostClassifier(random_seed=0, verbose=0), {"m__iterations": [300, 500], "m__depth": [4, 6], "m__learning_rate": [.03, .08], "m__auto_class_weights": ["SqrtBalanced", "Balanced"]}, "ord"),
}
def prep(x, kind):
    num = x.select_dtypes("number").columns.tolist(); cat = [c for c in x if c not in num]
    if kind == "hot":
        return ColumnTransformer([("n", StandardScaler(), num), ("c", OneHotEncoder(handle_unknown="ignore"), cat)])
    return ColumnTransformer([("n", "passthrough", num), ("c", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), cat)], verbose_feature_names_out=False)

def study(x, label):
    rows, fitted = [], {}
    for name, (m, grid, kind) in MODELS.items():
        s = RandomizedSearchCV(Pipeline([("p", prep(x, kind)), ("m", m)]), grid, n_iter=min(8, int(np.prod([len(v) for v in grid.values()]))),
                               scoring="average_precision", cv=StratifiedKFold(3, shuffle=True, random_state=0), random_state=0, n_jobs=1)
        s.fit(x.loc[idx_a], y[idx_a]); best = s.best_estimator_
        pv, pt = best.predict_proba(x.loc[idx_v])[:, 1], best.predict_proba(x.loc[idx_t])[:, 1]
        iso = IsotonicRegression(out_of_bounds="clip").fit(pv, y[idx_v])               # calibration : validation seulement
        cut = max(np.unique(np.quantile(pv, np.arange(.5, .995, .005))), key=lambda t: f1_score(y[idx_v], pv >= t))
        yt = y[idx_t]; hit = pt >= cut
        rows.append({"modele": name, "roc_auc": round(roc_auc_score(yt, pt), 4), "pr_auc": round(average_precision_score(yt, pt), 4),
                     "precision": round(precision_score(yt, hit, zero_division=0), 4), "rappel": round(recall_score(yt, hit), 4), "f1": round(f1_score(yt, hit), 4),
                     "alertes_pct": round(100 * hit.mean(), 1), "pr_auc_validation": round(average_precision_score(y[idx_v], pv), 4),
                     "brier_avant": round(brier_score_loss(yt, np.clip(pt, 0, 1)), 4), "brier_apres": round(brier_score_loss(yt, iso.predict(pt)), 4),
                     "confusion": confusion_matrix(yt, hit).tolist(), "reglages": {k[3:]: str(v) for k, v in s.best_params_.items()}})
        fitted[name] = (best, iso, cut, pt); print(label, rows[-1]["modele"], rows[-1]["roc_auc"], rows[-1]["pr_auc"], rows[-1]["f1"])
    rows.sort(key=lambda r: -r["pr_auc_validation"])                                   # choix sur la validation, jamais sur le test
    return rows, fitted

fair, fitted = study(d.drop(columns=IDS + SENSITIVE), "SANS données sensibles")
full, _ = study(d.drop(columns=IDS), "AVEC données sensibles")
name = fair[0]["modele"]; best, iso, cut, pt = fitted[name]; x = d.drop(columns=IDS + SENSITIVE)

# 3. Calibration du modèle choisi
plt.figure(figsize=(5, 4.4))
for lab, p, c in (("Avant", pt, GREY), ("Après", iso.predict(pt), NAVY)):
    a, b = calibration_curve(y[idx_t], np.clip(p, 0, 1), n_bins=8, strategy="quantile"); plt.plot(b, a, "o-", color=c, label=lab)
plt.plot([0, .4], [0, .4], ":", color="#bbb"); plt.xlabel("Probabilité annoncée"); plt.ylabel("Fraudes réelles"); plt.legend(frameon=False); plt.title("Calibration : " + name)
plt.tight_layout(); plt.savefig(FIG / "fraude_calibration.png", dpi=140); plt.show()

# 4. SHAP, sur le meilleur modèle à arbres
tree = name if name != "Régression logistique" else next(r["modele"] for r in fair if r["modele"] != name)
try:
    pipe = fitted[tree][0]; xt = pd.DataFrame(pipe["p"].transform(x.loc[idx_t]), columns=pipe["p"].get_feature_names_out())
    sv = shap.TreeExplainer(pipe["m"])(xt.astype(float).head(800))
    if sv.values.ndim == 3: sv = sv[:, :, 1]
    shap.plots.bar(sv, max_display=10, show=False); plt.title("Ce qui compte le plus (SHAP)"); plt.tight_layout(); plt.savefig(FIG / "fraude_shap_global.png", dpi=140, bbox_inches="tight"); plt.show()
    k = int(np.argmax(sv.values.sum(1))); shap.plots.waterfall(sv[k], max_display=8, show=False); plt.savefig(FIG / "fraude_shap_exemple.png", dpi=140, bbox_inches="tight"); plt.show()
except Exception as e:
    print("SHAP non calculé :", repr(e))

# 5. Résultats
(OUT / "models").mkdir(); joblib.dump({"modele": best, "calibration": iso, "seuil": float(cut), "colonnes": list(x)}, OUT / "models/fraude_tabulaire.joblib")
out = {"source": "shivamb/vehicle-claim-fraud-detection (Kaggle, CC0)", "dossiers": len(d), "fraudes_pct": round(100 * y.mean(), 1), "test": len(idx_t),
       "hasard_pr_auc": round(float(y[idx_t].mean()), 3), "decoupage": "70/15/15 stratifié, graine 42", "choix": name, "audit": audit, "modeles": fair, "modeles_avec_sensibles": full}
(OUT / "results/fraude_reelle.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
cols = ["modele", "roc_auc", "pr_auc", "precision", "rappel", "f1", "alertes_pct"]
print("\n===== SANS données sensibles (notre choix) ====="); print(pd.DataFrame(fair)[cols].to_string(index=False))
print("\n===== AVEC données sensibles (pour comparer) ====="); print(pd.DataFrame(full)[cols].to_string(index=False))
shutil.make_archive("/content/fraude_resultats", "zip", OUT)
try:
    shutil.copy("/content/fraude_resultats.zip", "/content/drive/MyDrive/vericlaim/fraude_resultats.zip")
except Exception: pass
try:
    from google.colab import files; files.download("/content/fraude_resultats.zip")
except ImportError: pass
