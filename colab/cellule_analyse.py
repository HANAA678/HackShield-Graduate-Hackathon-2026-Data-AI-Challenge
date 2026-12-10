# À coller dans une NOUVELLE cellule, tout en bas du notebook, quand l'entraînement est fini (25/25).
# 1. mesure la vision   2. teste la fraude sur de vraies données   3. teste la recherche par sens
# Si une partie échoue, les autres continuent. À la fin : vision_resultats.zip
import json, random, shutil
from collections import Counter
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from ultralytics import YOLO

ETAT = {}
try:
    assert not ESSAI_RAPIDE, "Mettez ESSAI_RAPIDE = False et relancez les sections 2 à 4"
except NameError:
    raise SystemExit("Relancez d'abord les sections 1, 2, 3 et 4, puis cette cellule.")
RUN = SAVE / "run"
model = YOLO(str(RUN / "weights/best.pt"))
OUT = Path("/content/vision_resultats"); shutil.rmtree(OUT, ignore_errors=True)
FIG = OUT / "results/vision"; FIG.mkdir(parents=True); (OUT / "models").mkdir()
R = random.Random(0)

def boxes(part, stem):
    f = WORK / "labels" / part / (stem + ".txt")
    return [list(map(float, l.split())) for l in f.read_text().splitlines()] if f.exists() else []

# ---------- 1. Vision ----------
try:
    # 1. Exploration des données
    count, per, area = Counter(), [], []
    for f in (WORK / "labels/train").glob("*.txt"):
        b = boxes("train", f.stem); per.append(len(b))
        for c, _, _, w, h in b:
            count[model.names[int(c)]] += 1; area.append(100 * w * h)
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
    names, vals = zip(*count.most_common()); ax[0].barh(names[::-1], vals[::-1], color="#00008f"); ax[0].set_title("Dommages annotés")
    ax[1].hist(np.clip(per, 0, 10), bins=range(1, 12), color="#00008f"); ax[1].set_title("Dommages par photo (10 et plus regroupés)")
    ax[2].hist(area, bins=30, color="#00008f"); ax[2].set_title("Taille du dommage (% de la photo)")
    plt.tight_layout(); plt.savefig(FIG / "eda.png", dpi=140); plt.show()

    # 2. Zones sans dommage annoté, découpées dans les photos : elles servent de « fausses alertes » possibles
    def healthy(part, limit):
        out, files = [], sorted((WORK / "images" / part).iterdir()); R.shuffle(files)
        for p in files:
            if len(out) >= limit: break
            try:
                with Image.open(p) as orig: im = orig.convert("RGB")
            except Exception: continue
            if not boxes(part, p.stem): continue
            W, H = im.size; s = int(min(W, H) * .45)
            if s < 200: continue
            for _ in range(8):
                x, y = R.randrange(W - s + 1), R.randrange(H - s + 1)
                if all((cx + w / 2) * W < x or (cx - w / 2) * W > x + s or (cy + h / 2) * H < y or (cy - h / 2) * H > y + s
                       for _, cx, cy, w, h in boxes(part, p.stem)):
                    out.append(im.crop((x, y, x + s, y + s))); break
        return out

    def best(images):
        return [max([float(c) for c in r.boxes.conf], default=0.0)
                for start in range(0, len(images), 16)
                for r in model.predict(images[start:start+16], conf=.05, imgsz=640, verbose=False)]

    def photos(part):
        return [str(p) for p in sorted((WORK / "images" / part).iterdir())]

    # 3. Seuil choisi sur la VALIDATION : le plus bas qui garde au plus 10 % de fausses alertes
    good, bad = best(photos("val")), best(healthy("val", 400))
    grid = [round(x, 2) for x in np.arange(.25, .81, .05)]
    rate = lambda v, t: sum(x >= t for x in v) / len(v) if v else None
    candidates = [t for t in grid if bad and rate(bad, t) <= .10]
    sure = candidates[0] if candidates else .50
    calibration_valid = bool(candidates)
    # 4. Mesure sur le TEST, une seule fois
    good_t, bad_t = best(photos("test")), best(healthy("test", 400))
    calib = {"sure": sure, "calibration_valid": calibration_valid, "test_dommage_trouve_pct": round(100 * rate(good_t, sure), 1),
             "test_fausses_alertes_pct": round(100 * rate(bad_t, sure), 1) if bad_t else None,
             "test_photos": len(good_t), "test_zones_saines": len(bad_t),
             "limite": "Les zones saines sont des morceaux de photos sans dommage annoté, pas de vraies voitures intactes."}
    (OUT / "models/vision_calibration.json").write_text(json.dumps(calib, indent=2, ensure_ascii=False), encoding="utf-8")
    plt.figure(figsize=(6, 4))
    plt.plot(grid, [100 * rate(good, t) for t in grid], color="#00008f", label="Photos abîmées trouvées")
    if bad: plt.plot(grid, [100 * rate(bad, t) for t in grid], color="#d3121a", label="Fausses alertes (zones saines)")
    plt.axvline(sure, ls=":", color="gray"); plt.xlabel("Seuil de confiance"); plt.ylabel("%"); plt.legend(frameon=False)
    plt.title("Choix du seuil, sur la validation"); plt.tight_layout(); plt.savefig(FIG / "seuil.png", dpi=140); plt.show()

    # Note finale sur le TEST (mAP), si la section 7 n'a pas été exécutée
    vm = SAVE / "vision_metrics.json"
    if not vm.exists() or json.loads(vm.read_text(encoding="utf-8")).get("essai_rapide"):
        v = model.val(data=str(WORK / "data.yaml"), split="test", project="/content/val", name="final", exist_ok=True)
        vm.write_text(json.dumps({"map50": round(float(v.box.map50), 4), "map50_95": round(float(v.box.map), 4),
            "precision": round(float(v.box.mp), 4), "recall": round(float(v.box.mr), 4), "test_photos": len(good_t),
            "epochs": 25, "essai_rapide": False,
            "par_classe": {model.names[int(c)]: round(float(a), 3) for c, a in zip(v.box.ap_class_index, v.box.ap50)}},
            indent=2, ensure_ascii=False), encoding="utf-8")
    shutil.copy(vm, OUT / "results/vision_metrics.json")
    print("NOTE VISION :", vm.read_text(encoding="utf-8"))
    for src_, dst in (("results.png", "entrainement.png"), ("confusion_matrix_normalized.png", "confusion.png"),
                      ("BoxPR_curve.png", "precision_rappel.png"), ("results.csv", "entrainement.csv")):
        if (RUN / src_).exists(): shutil.copy(RUN / src_, FIG / dst)
    # Pas de photos de véhicules dans le ZIP de résultats.
    ETAT["Vision"] = "ok"
except Exception as e:
    ETAT["Vision"] = repr(e)

# ---------- 2. Fraude sur de vraies données ----------
try:

    import kagglehub
    from sklearn.compose import make_column_selector, make_column_transformer
    from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import average_precision_score, precision_score, recall_score, roc_auc_score, f1_score, precision_recall_curve
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    import pandas as pd
    d = pd.read_csv(next(Path(kagglehub.dataset_download("shivamb/vehicle-claim-fraud-detection")).rglob("*.csv")))
    y = d["FraudFound_P"].astype(int)
    # Identifiants : ils feraient tricher le modèle. Âge, sexe, situation familiale : exclus par équité.
    x = d.drop(columns=[c for c in ("FraudFound_P", "PolicyNumber", "RepNumber", "Age", "AgeOfPolicyHolder",
                                    "Sex", "MaritalStatus") if c in d])
    xa, xt, ya, yt = train_test_split(x, y, test_size=.2, stratify=y, random_state=0)
    xa, xv, ya, yv = train_test_split(xa, ya, test_size=.25, stratify=ya, random_state=0)
    num, cat = make_column_selector(dtype_include="number"), make_column_selector(dtype_exclude="number")
    prep = lambda: make_column_transformer((StandardScaler(), num), (OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat))
    models = {"Régression logistique": LogisticRegression(max_iter=2000, class_weight="balanced"),
              "Random Forest": RandomForestClassifier(300, class_weight="balanced", min_samples_leaf=3, random_state=0, n_jobs=-1),
              "Gradient boosting": HistGradientBoostingClassifier(class_weight="balanced", max_iter=200, learning_rate=.06, random_state=0)}
    try:
        from xgboost import XGBClassifier
        models["XGBoost"] = XGBClassifier(n_estimators=250, max_depth=4, learning_rate=.06, subsample=.9, scale_pos_weight=float((ya == 0).sum() / (ya == 1).sum()), random_state=0)
    except ImportError:
        pass
    rows, curves = [], {}
    for name, m in models.items():
        pipe = make_pipeline(prep(), m).fit(xa, ya)
        pv, pt = pipe.predict_proba(xv)[:, 1], pipe.predict_proba(xt)[:, 1]
        cut = max(np.quantile(pv, np.arange(.5, .99, .01)), key=lambda t: f1_score(yv, pv >= t))   # seuil : validation
        curves[name] = pt
        rows.append({"modele": name, "roc_auc": round(roc_auc_score(yt, pt), 3), "pr_auc": round(average_precision_score(yt, pt), 3),
                     "precision": round(precision_score(yt, pt >= cut, zero_division=0), 3), "rappel": round(recall_score(yt, pt >= cut), 3),
                     "f1": round(f1_score(yt, pt >= cut), 3), "roc_auc_validation": round(roc_auc_score(yv, pv), 3)})
    rows.sort(key=lambda r: -r["roc_auc_validation"])
    out = {"source": "shivamb/vehicle-claim-fraud-detection (Kaggle, CC0)", "dossiers": len(d), "fraudes_pct": round(100 * y.mean(), 1),
           "test": len(yt), "hasard_pr_auc": round(yt.mean(), 3), "exclus": ["identifiants", "âge", "sexe", "situation familiale"], "modeles": rows}
    (OUT / "results/fraude_reelle.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    plt.figure(figsize=(6, 4))
    for (name, p), c in zip(curves.items(), ("#8a8fae", "#f0a020", "#00008f", "#d3121a")):
        a, b, _ = precision_recall_curve(yt, p); plt.plot(b, a, color=c, label=name)
    plt.axhline(yt.mean(), ls=":", color="#999"); plt.xlabel("Rappel"); plt.ylabel("Précision"); plt.ylim(0, 1); plt.legend(frameon=False)
    plt.title("Fraude : 15 420 dossiers publics"); plt.tight_layout(); (OUT / "results/figures").mkdir(parents=True, exist_ok=True)
    plt.title(f"Fraude : {len(d)} dossiers publics, test sur {len(yt)}"); plt.savefig(OUT / "results/figures/fraude_reelle.png", dpi=140); plt.show()
    print(pd.DataFrame(rows).to_string(index=False))
    ETAT["Fraude"] = "ok"
except Exception as e:
    ETAT["Fraude"] = repr(e)

# ---------- 3. Recherche de clauses par le sens ----------
try:

    import subprocess, sys
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "sentence-transformers"], check=True)
    from sentence_transformers import SentenceTransformer
    B = {"B-1": ("Incendie", "Les dommages dus au feu ou à une explosion sont garantis, sauf acte volontaire."),
         "B-2": ("Responsabilité civile", "Les dégâts causés aux tiers sont pris en charge sans limite pour les blessures."),
         "B-3": ("Panne et usure", "L'usure normale, le défaut d'entretien et la casse mécanique sont exclus."),
         "B-4": ("Assistance", "Le dépannage et le remorquage sont organisés 24 heures sur 24 jusqu'au garage."),
         "B-5": ("Objets personnels", "Les effets laissés dans l'habitacle sont remboursés jusqu'à 300 euros."),
         "B-6": ("Franchise kilométrique", "L'assistance n'intervient qu'à plus de 25 kilomètres du domicile."),
         "B-7": ("Expertise", "Un expert évalue les réparations dont le coût dépasse 1 500 euros."),
         "B-8": ("Résiliation", "Le contrat peut être arrêté à tout moment après un an, sans frais."),
         "B-9": ("Usage professionnel", "Les livraisons et le transport de personnes contre paiement ne sont pas garantis.")}
    D = {"D-1": ("Own damage", "Collision repairs are paid when the policy is active on the day of the event."),
         "D-2": ("Wear and breakdown", "Mechanical or electrical breakdown without impact is not covered."),
         "D-3": ("Supporting documents", "The insured sends photographs and a repair estimate. Missing items lead to human review."),
         "D-4": ("Inconsistent statements", "Contradictions between dates, estimates and damage trigger a fraud review, which proves nothing."),
         "D-5": ("Excess", "The deductible is taken off every accepted repair amount."),
         "D-6": ("Young drivers", "The excess doubles when the driver has held a licence for less than two years."),
         "D-7": ("Territory", "The policy applies in Morocco and in the European Union.")}
    QB = [("Ma voiture a pris feu", "B-1"), ("J'ai blessé un piéton", "B-2"), ("Les freins sont usés", "B-3"),
          ("La boîte de vitesses est cassée", "B-3"), ("Je veux une dépanneuse", "B-4"),
          ("Il faut remorquer mon véhicule", "B-4"), ("On a pris mon ordinateur dans la voiture", "B-5"),
          ("Je suis en panne à dix kilomètres de chez moi", "B-6"), ("Qui évalue le coût des réparations ?", "B-7"),
          ("Comment arrêter mon contrat ?", "B-8"), ("Je livre des repas avec ma voiture", "B-9"),
          ("Explosion du réservoir", "B-1"), ("Dégâts sur la voiture d'un tiers", "B-2"),
          ("Je suis chauffeur payé par des passagers", "B-9")]
    QD = [("Choc sur un parking, mon contrat est actif", "D-1"), ("Panne électrique", "D-2"),
          ("Il manque les photos", "D-3"), ("Les dates et le devis se contredisent", "D-4"),
          ("Quelle franchise ?", "D-5"), ("J'ai le permis depuis six mois", "D-6"), ("Accident en Espagne", "D-7"),
          ("Who pays after a collision?", "D-1"), ("How much is deducted?", "D-5"), ("New driver", "D-6"),
          ("Can I drive in France?", "D-7"), ("conflicting declarations", "D-4")]



    res = {}
    for tag, mid, pre in (("MiniLM multilingue", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", ("", "")),
                          ("E5 multilingue", "intfloat/multilingual-e5-small", ("query: ", "passage: "))):
        st, ranks = SentenceTransformer(mid), []
        for doc, qs in ((B, QB), (D, QD)):
            ids = list(doc); emb = st.encode([pre[1] + t + ". " + x for t, x in doc.values()], normalize_embeddings=True)
            for q, good_id in qs:
                s = emb @ st.encode(pre[0] + q, normalize_embeddings=True)
                ranks.append([ids[i] for i in np.argsort(-s)].index(good_id) + 1)
        res[tag] = {"precision_at_1": round(sum(r == 1 for r in ranks) / len(ranks), 3), "recall_at_3": round(sum(r <= 3 for r in ranks) / len(ranks), 3),
                    "mrr": round(sum(1 / r for r in ranks) / len(ranks), 3), "questions": len(ranks)}
    (OUT / "results/rag_embeddings.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))
    ETAT["RAG"] = "ok"
except Exception as e:
    ETAT["RAG"] = repr(e)

# ---------- 4. Tout rassembler ----------
shutil.copy(RUN / "weights/best.pt", OUT / "models/vision.pt")
shutil.make_archive("/content/vision_resultats", "zip", OUT)
shutil.copy("/content/vision_resultats.zip", SAVE / "vision_resultats.zip")
print("\n===== RÉSUMÉ =====")
for t, s in ETAT.items(): print(("OK   " if s == "ok" else "ÉCHEC"), t, "" if s == "ok" else s)
print("Copie de secours sur votre Drive :", SAVE / "vision_resultats.zip")
try:
    from google.colab import files; files.download("/content/vision_resultats.zip")
except ImportError:
    pass
