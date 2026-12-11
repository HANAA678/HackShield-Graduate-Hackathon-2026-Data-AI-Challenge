"""Rapport PDF : python -m tools.build_report

Les chiffres viennent de results/metrics.json, l'équipe de rapport/equipe.json."""
import json
from html import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)
from backend.ingest import ROOT

NAVY, RED, TINT = colors.HexColor("#00008f"), colors.HexColor("#d3121a"), colors.HexColor("#eef0fa")
BODY = ParagraphStyle("b", fontName="Helvetica", fontSize=10.5, leading=15, spaceAfter=7)
CELL = ParagraphStyle("c", BODY, fontSize=9.5, leading=12.5, spaceAfter=0)
HEAD = ParagraphStyle("hd", CELL, fontName="Helvetica-Bold", textColor=colors.white)
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=16, leading=20, spaceBefore=14,
                    spaceAfter=7, textColor=NAVY, keepWithNext=1)
H2 = ParagraphStyle("h2", H1, fontSize=12, leading=16, spaceBefore=8, spaceAfter=4)
NOTE = ParagraphStyle("n", BODY, fontSize=9, leading=12, textColor=colors.HexColor("#555a77"))
W = A4[0] - 4 * cm

m = json.loads((ROOT / "results/metrics.json").read_text("utf-8"))
team = json.loads((ROOT / "rapport/equipe.json").read_text("utf-8"))
s, x, f, q = m["synthetic"], m["metrics"], m["fraud_metrics"], m["evidence_quality"]
old = [json.loads((ROOT / f"results/history/test-{n}.json").read_text("utf-8"))["synthetic"]
       for n in range(1, 12)]


def data(name):
    f = ROOT / "results" / name
    return json.loads(f.read_text("utf-8")) if f.exists() else None


rag, scans, ml = data("rag.json"), data("ocr.json"), data("fraude_ml.json")
abl, real, sem = data("ablation.json"), data("fraude_reelle.json"), data("rag_embeddings.json")
leak = data("fuites.json")
whole, sound, risk = data("vision_intactes.json"), data("audio.json"), data("risk_coverage.json")
before, after = data("comparaison/avant.json"), data("comparaison/apres.json")
vis, cal = data("vision_metrics.json"), None
if (ROOT / "models/vision_calibration.json").exists():
    cal = json.loads((ROOT / "models/vision_calibration.json").read_text("utf-8"))
n, cautious = s["cases"], sum(not e["serious"] for e in s["errors"])


def fr(v, d=1):
    return f"{v:.{d}f}".replace(".", ",").removesuffix(",0")


def pc(a, b):
    return f"{a} sur {b} ({fr(100 * a / b)} %)"


def p(t):
    return Paragraph(t, BODY)


def bullets(*items):
    return [Paragraph("• " + t, ParagraphStyle("li", BODY, leftIndent=12, firstLineIndent=-10,
                                                spaceAfter=4)) for t in items]


def table(rows, widths):
    t = Table([[Paragraph(c, HEAD if i == 0 else CELL) for c in r] for i, r in enumerate(rows)],
              colWidths=[W * w for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, TINT]),
        ("LINEBELOW", (0, 0), (-1, -1), .4, colors.HexColor("#d5d8ea")),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("NOSPLIT", (0, 0), (-1, -1))]))
    t.spaceAfter = 9
    return t


def picture(name, width=W):
    img = Image(str(ROOT / "rapport" / name))
    img.drawHeight *= width / img.drawWidth
    img.drawWidth = width
    if img.drawHeight > 11.5 * cm:
        img.drawWidth *= 11.5 * cm / img.drawHeight
        img.drawHeight = 11.5 * cm
    return img


def flow():
    """Schéma d'architecture."""
    def box(t, fill=TINT, ink=colors.black):
        return Paragraph(f"<b>{t}</b>", ParagraphStyle(
            "bx", CELL, alignment=1, textColor=ink, backColor=fill, borderPadding=6))
    arrow = Paragraph("|", ParagraphStyle("a", CELL, alignment=1))
    rows = [box("Dossier : formulaire, photos, devis, message vocal"), arrow,
            box("Validation et classification (code)"), arrow,
            Table([[box(t) for t in ("Agent formulaire", "Agent image", "Agent devis", "Agent audio")]],
                  colWidths=[W / 4] * 4), arrow,
            box("EvidenceStore : chaque preuve est contrôlée, puis le registre est scellé", NAVY, colors.white),
            arrow, Table([[box("Clauses du contrat (BM25)"), box("Signaux de fraude"),
                           box("Contradictions")]], colWidths=[W / 3] * 3), arrow,
            box("Arbitre aveugle : ni fichier, ni réseau, ni nom de pièce", RED, colors.white), arrow,
            box("Contrôle à 3 niveaux. Rejet : second essai, puis revue humaine"), arrow,
            box("Décision, citations et projet de lettre")]
    out = []
    for r in rows:
        out += [r, Spacer(1, 4 if r is arrow else 7)]
    return out


err = {}
for e in s["errors"]:
    err.setdefault((e["case"], e["expected"], e["got"]), []).append(e)
LAB = {"covered": "pris en charge", "not_covered": "non couvert", "undetermined": "indéterminé",
       "automatic": "automatique", "human_review": "revue humaine", "fraud_review": "revue fraude"}


def say(t):
    return ", ".join(LAB[k] for k in t.split(" / "))


todo = "A COMPLETER" in json.dumps(team)
story = [
    Paragraph("VeriClaim", ParagraphStyle("t", H1, fontSize=34, leading=40, spaceBefore=0)),
    Paragraph("Arbitrage de sinistres automobiles : chaque décision porte sa preuve",
              ParagraphStyle("st", BODY, fontSize=13.5, leading=18, spaceAfter=4)),
    Paragraph("HackShield Graduate Hackathon 2026, Data et IA", NOTE), Spacer(1, 8),
    p("VeriClaim reçoit un dossier de sinistre (formulaire, photos, devis), en extrait des preuves "
      "identifiées, cherche les contradictions, et propose une décision qui cite ses preuves et le "
      "contrat. Au moindre doute, le dossier va chez un humain."),
    table([["Résultat", "Mesure"], ["Cas officiels conformes", s["official_correct"]],
           [f"Décisions justes sur {n} dossiers de test", pc(s["decision_correct"], n)],
           ["Décisions automatiques à tort", f"{s['serious_errors']} sur {n} dossiers"],
           ["Citations qui existent dans le registre", q["valid_citations"]],
           ["Décisions truquées acceptées", f"{s['invalid_decisions_accepted']} sur {s['invalid_decisions_tested']} essais"],
           ["Temps et coût par dossier", f"{fr(x['mean_latency_ms'])} ms en moyenne, 0 EUR"]], [.6, .4]),
    Paragraph("1. Équipe", H1),
    p(f"Équipe : <b>{escape(team['equipe'])}</b>. Branche : <b>{escape(team['branche'])}</b>."),
    table([["Équipe", "Membre", "E-mail", "Rôle"]] + [[escape(team["equipe"]), escape(t["nom"]), escape(t["email"]), escape(t["role"])]
                                                      for t in team["membres"]], [.18, .24, .34, .24]),
    Paragraph("2. Le projet", H1),
    p("Un gestionnaire croise un formulaire, des photos, un devis et un contrat. Les erreurs "
      "viennent souvent d'un écart entre deux pièces : un montant très supérieur au devis, un devis "
      "daté d'avant l'accident, une réparation qui ne correspond pas à la photo."),
    *bullets("<b>Les agents lisent, des règles décident.</b> La décision est reproductible.",
             "<b>L'arbitre est aveugle.</b> Il ne reçoit que les preuves. Ouvrir un fichier ou le réseau pendant la décision est bloqué.",
             "<b>Aucune conclusion sans preuve.</b> Une citation inventée fait rejeter la décision.",
             "<b>Un signal n'est pas une accusation.</b> Il envoie le dossier à un gestionnaire.",
             "<b>Le gestionnaire peut demander « Et si ? ».</b> Le moteur montre ce qui débloquerait le dossier, et prépare la demande de pièces au client."),
    Paragraph("L'écran du gestionnaire : CLM-SYN-003, envoyé en vérification approfondie", H2),
    p("En haut, la prochaine action et les chiffres clés : montant déclaré, devis, franchise, écart. "
      "Des onglets séparent la vue d'ensemble, le détail des pièces, la traçabilité et les outils. "
      "Un filtre trie les dossiers : à traiter, incomplets, alertes de risque, traités automatiquement."),
    picture("ecran-dossier.png"),
    Paragraph("Les traits rouges relient les preuves qui se contredisent. Le vocabulaire affiché est celui du métier ; les noms techniques restent dans le code et l'API.", NOTE),
    Paragraph("3. Architecture et déroulement", H1), *flow(),
    p("Le coordinateur est du code. Il fixe les étapes, les nouveaux essais et les cinq états "
      "d'erreur demandés : invalid_input, low_quality, extraction_failed, citation_invalid et "
      "needs_human_review."),
    Paragraph("Les trois niveaux de contrôle", H2),
    *bullets("<b>Structure :</b> champs, types, route et score cohérents.",
             "<b>Existence :</b> chaque preuve et chaque clause citée existe dans ce dossier.",
             "<b>Justification :</b> les preuves soutiennent la conclusion et le montant est recalculé."),
    Paragraph("La traçabilité à l'écran", H2), picture("ecran-tracabilite.png"), Spacer(1, 8),
    Paragraph("4. Données et sources", H1),
    table([["Source", "Usage", "Licence"],
           ["Kit officiel : 4 cas et 1 exemple", "Développement et démonstration", "Fourni par les organisateurs"],
           [f"{s['tuning']['cases']} dossiers synthétiques", "Réglage des règles", "Créés par l'équipe"],
           [f"{n} dossiers synthétiques", "Test final", "Créés par l'équipe"],
           ["Vehicle claim fraud (Kaggle, shivamb)", "Étude de fraude séparée", "CC0"],
           ["Car damage detection (Kaggle, anujms)", "Voitures intactes. Aucune image dans le dépôt", "À vérifier"],
           ["FLEURS, français (Google)", "Mesure de la voix. Aucun son dans le dépôt", "CC BY 4.0"],
           ["VehiDE (Kaggle)", "Entraînement facultatif de la vision. Aucune image dans le dépôt",
            "Apache 2.0 indiquée sur la page"]], [.34, .4, .26]),
    Paragraph("5. Modèles, algorithmes et technologies", H1),
    table([["Besoin", "Choix", "Nature"],
           ["API, schémas, sauvegarde", "Python, FastAPI, Pydantic, SQLite", "Déterministe"],
           ["Devis", "pypdf et expressions régulières", "Déterministe"],
           ["Récit du client", "Règles de lecture, français et anglais", "Déterministe"],
           ["Clauses du contrat", "Recherche hybride : BM25, n-grammes de caractères, réordonnancement", "Déterministe"],
           ["Fraude", "Score = 1 - 0,88 x 0,44 puissance nombre de contradictions", "Déterministe"],
           ["Comptes et droits", "Mots de passe scrypt, sessions, contrôle côté serveur", "Déterministe"],
           ["Vraies photos", "YOLO entraîné sur VehiDE, si le modèle est installé", "Probabiliste, facultatif"],
           ["PDF scannés", "RapidOCR, si installé. Montant confirmé par un humain s'il diffère du montant déclaré", "Probabiliste, facultatif"],
           ["Message vocal", "Whisper local, si installé", "Probabiliste, facultatif"]], [.26, .48, .26]),
    p("Le poids des signaux est choisi pour respecter la clause C-04 : une seule contradiction "
      "matérielle suffit à atteindre le seuil de 0,60. Il n'est pas appris sur des données."),
    Paragraph("6. Modifications apportées au projet de départ", H1),
    *bullets("Ajouté : le moteur, l'interface, les tests, l'évaluation, la documentation et ce rapport.",
             "Remplacé : le README. Complété : .gitignore et SUBMISSION.md.",
             "Non modifié : les données fournies et le schéma officiel de l'EvidenceStore."),
    Paragraph("7. Protocole de test", H1),
    p("Les règles sont figées par empreinte avant l'écriture du jeu de test. Les réponses attendues "
      "viennent de la lecture du contrat. Quand on lit les erreurs d'un jeu pour corriger le moteur, "
      "ce jeu devient un jeu de réglage et on en écrit un nouveau, avec d'autres formulations. Le tableau montre "
      "tous les jeux, même les moins bons : chaque erreur lue a servi à corriger le moteur, puis un jeu neuf l'a mesuré. "
      "Depuis la dernière mesure, une règle a été corrigée (section 9), et un message vocal mal entendu ou non lu part chez un humain ; "
      "ces changements ne concernent pas les autres dossiers du test."),
    table([["Jeu de test", "Décisions justes", "Décisions automatiques à tort"],
           *[[f"Test {i}, devenu réglage", pc(o["decision_correct"], o["cases"]), str(o["serious_errors"])]
             for i, o in enumerate(old, 1)],
           ["<b>Test final</b>", f"<b>{pc(s['decision_correct'], n)}</b>", f"<b>{s['serious_errors']}</b>"]], [.36, .34, .3]),
    p(f"Les jeux ne sont pas identiques, donc leurs scores ne se comparent pas directement. Sur les "
      f"{s['tuning']['cases']} dossiers de réglage, le moteur fait {pc(s['tuning']['decision_correct'], s['tuning']['cases'])} : "
      "ce chiffre ne prouve rien, car les règles ont été ajustées dessus."),
    *([p(f"<b>Recherche de fuites.</b> Aucun dossier du test n'est dans les jeux de réglage. Mais sur {leak['phrases_test']} phrases du test, "
         f"{leak['phrases_identiques']} y sont à l'identique et {leak['phrases_tres_proches']} leur ressemblent beaucoup. Sans les dossiers concernés, "
         f"le score est de {pc(leak['justes_sans_phrase_commune'], leak['dossiers_sans_phrase_commune'])}.")] if leak else []),
    Paragraph("Avant et après, sur le même test final", H2),
    table([["Mesure", "Version V16", "Version finale"],
           *[[t, f"{before[k]} sur {before['cases']}", f"{after[k]} sur {after['cases']}"] for t, k in (
               ("Décisions justes", "decision_correct"), ("Bonne orientation", "routing_correct"),
               ("Décisions automatiques à tort", "serious_errors"))]], [.4, .3, .3]),
    Paragraph("8. Résultats", H1),
    table([["Mesure sur le test final", "Résultat"],
           ["Décisions justes", f"{pc(s['decision_correct'], n)}, intervalle à 95 % : {fr(s['decision_ci95'][0])} à {fr(s['decision_ci95'][1])} %"],
           ["Bonne orientation", f"{pc(s['routing_correct'], n)}, intervalle à 95 % : {fr(s['routing_ci95'][0])} à {fr(s['routing_ci95'][1])} %"],
           ["Précision des décisions automatiques", f"{fr(q['automatic_routing_precision'])} %"],
           ["Dossiers envoyés à un humain", f"{fr(x['human_review_rate_pct'])} %"],
           ["Montants exacts, sur les devis texte et PDF", s["field_amount"]],
           ["Dates exactes", s["field_date"]],
           ["Décisions dont les citations passent les 3 niveaux", q["supporting_citations"]],
           ["Temps moyen / 95e centile", f"{fr(x['mean_latency_ms'])} ms / {fr(x['p95_latency_ms'])} ms"],
           ["Dossiers où un agent signale un problème", f"{fr(x['failure_rate_pct'])} %, surtout des pièces illisibles ou inconnues"]], [.5, .5]),
    Paragraph("Détection de fraude", H2),
    p(f"{f['confusion_matrix'][1][1]} dossiers à contradiction trouvés sur "
      f"{sum(f['confusion_matrix'][1])}. Précision {fr(100 * f['precision'])} %, rappel "
      f"{fr(100 * f['recall'])} %, F1 {fr(f['f1'], 2)}. Aucune fausse alerte sur ce jeu. Ces contradictions "
      "sont écrites par nous : de vraies fraudes sont plus difficiles."
      if not any(e["serious"] and "fraud" in e["expected"] for e in s["errors"]) else
      f"Précision {fr(100 * f['precision'])} %, rappel {fr(100 * f['recall'])} %."),
    picture("../results/figures/fraude_courbes.png"),
    p("Nous avons comparé nos règles à deux modèles d'apprentissage, entraînés sur les dossiers de "
      "réglage :"),
    table([["Méthode", "Précision", "Rappel", "F1", "Aire ROC"],
           *[[t["method"], f"{fr(100 * t['precision'])} %", f"{fr(100 * t['recall'])} %", fr(t["f1"], 2),
              fr(t["roc_auc"], 2)] for t in ml["models"]]], [.36, .16, .16, .16, .16]),
    p("Le meilleur modèle ne fait pas mieux. Nous gardons les règles, car elles s'expliquent. Limite : "
      "les étiquettes suivent la clause C-04, donc cette comparaison ne dit rien de vraies fraudes."),
    *([Paragraph("Étude séparée : fraude sur de vraies données publiques", H2),
       p(f"{real['dossiers']} dossiers publics (Kaggle, CC0), dont {fr(real['fraudes_pct'])} % de fraudes, test sur "
         f"{real['test']}. Le modèle est choisi sur la validation. Nous avons retiré les identifiants, ainsi que l'âge, "
         "le sexe et la situation familiale, par équité."),
       table([["Modèle", "Aire ROC", "Précision moyenne", "Précision", "Rappel", "F1"],
              *[[t["modele"], fr(t["roc_auc"], 2), fr(t["pr_auc"], 2), f"{fr(100 * t['precision'])} %",
                 f"{fr(100 * t['rappel'])} %", fr(t["f1"], 2)] for t in real["modeles"]]], [.28, .14, .2, .14, .12, .12]),
       *([p("Avec l'âge, le sexe et la situation familiale, l'aire ROC du modèle choisi serait de "
            f"{fr(real['modeles_avec_sensibles'][0]['roc_auc'], 2)} et son F1 de {fr(real['modeles_avec_sensibles'][0]['f1'], 2)}.")]
         if real.get("modeles_avec_sensibles") else []),
       p(f"Au hasard, la précision moyenne serait de {fr(real['hasard_pr_auc'], 2)}. Le modèle choisi est {real.get('choix', real['modeles'][0]['modele'])}. Les fausses alertes restent "
         "nombreuses : ce modèle n'entre donc pas dans nos décisions. Cela confirme la clause C-04, un score "
         "ne prouve rien."),
       *[picture(f"../results/figures/{k}.png", W * .6) for k in ("fraude_reelle", "fraude_calibration", "fraude_shap_global")
         if (ROOT / f"results/figures/{k}.png").exists()]] if real else []),
    picture("../results/figures/confusion.png"),
    Paragraph("Recherche de clauses (RAG)", H2),
    table([["Méthode, sur 26 questions de test", "Bonne clause en premier", "Dans les 3 premières", "MRR"],
           *[[t, f"{fr(100 * rag['test'][k]['precision_at_1'])} %", f"{fr(100 * rag['test'][k]['recall_at_3'])} %",
              fr(rag["test"][k]["mrr"], 2)] for t, k in (("BM25 seul", "bm25"), ("Hybride et réordonnancement", "full"))],
           *[[n, f"{fr(100 * rag['test'][k]['precision_at_1'])} %", f"{fr(100 * rag['test'][k]['recall_at_3'])} %",
              fr(rag["test"][k]["mrr"], 2)] for k, n in (("minilm+mots", "BM25 et MiniLM fusionnés"), ("e5+mots", "BM25 et E5 fusionnés"))
             if k in rag["test"]],
           *[[f"{k} seul", f"{fr(100 * v['precision_at_1'])} %",
              f"{fr(100 * v['recall_at_3'])} %", fr(v["mrr"], 2)] for k, v in (sem or {}).items()]],
          [.4, .22, .22, .16]),
    p("Mesuré sur deux contrats synthétiques jamais vus. Le réordonnancement n'apporte rien de plus que "
      "l'hybride sur ce test. Quand MiniLM est installé, il s'ajoute d'office à BM25. Sur les 16 questions de "
      f"validation, la fusion BM25 et MiniLM (MRR {fr(rag['reglage'].get('minilm+mots', rag['reglage']['full'])['mrr'], 2)}) égale notre hybride "
      f"({fr(rag['reglage']['full']['mrr'], 2)}). MiniLM seul est meilleur sur le test, mais choisir d'après le test serait tricher : nous gardons les deux "
      "recherches, qui ne peuvent qu'ajouter une clause." + ("" if sem else " Un modèle d'embeddings peut être activé en plus ; il ne fait qu'ajouter des clauses à examiner.")),
    Paragraph("OCR des devis scannés", H2),
    table([["Scans simulés", "Montant exact", "Montant faux", "Refusé", "Date exacte"],
           *[[k, f"{v['montant_exact']} sur {v['pdf']}", str(v["montant_faux"]), str(v["refuse"]), f"{v['date_exacte']} sur {v['pdf']}"]
             for k, v in scans["niveaux"].items()]], [.28, .18, .18, .18, .18]),
    p(f"Chaque scan est lu trois fois, et deux lectures doivent donner le même montant. Malgré cela, un scan très dégradé peut donner un montant faux. C'est pourquoi un montant lu par OCR doit coïncider avec "
      f"le montant déclaré ; sinon, un humain confirme. Temps moyen : {scans['latence_moyenne_ms']} ms."),
    *([Paragraph("Vision sur de vraies photos", H2),
       p(f"YOLO, {vis['epochs']} époques, {vis['test_photos']} photos de test VehiDE : mAP50 {fr(vis['map50'], 2)}, "
         f"mAP50-95 {fr(vis['map50_95'], 2)}, précision {fr(vis['precision'], 2)}, rappel {fr(vis['recall'], 2)}."
         + (f" Au seuil de {fr(cal['sure'], 2)}, choisi sur la validation : {fr(cal['test_dommage_trouve_pct'])} % des "
            f"photos abîmées trouvées et {fr(cal['test_fausses_alertes_pct'])} % de fausses alertes sur des zones saines."
            if cal and cal.get("calibration_valid", True) and cal.get("test_fausses_alertes_pct") is not None and cal.get("test_dommage_trouve_pct") is not None else "")
         + (" Pour payer sans humain, il faut au moins 0,70. Les courbes qui suivent sont celles de la validation." if (ROOT / "results/vision").exists() else ""))]
      + [picture(f"../results/vision/{f}.png", W * (1 if f in ("eda", "entrainement") else .62)) for f in ("eda", "entrainement", "precision_rappel", "confusion", "seuil")
         if (ROOT / f"results/vision/{f}.png").exists()]
      if vis and not vis.get("essai_rapide") else
      [Paragraph("Vision sur de vraies photos", H2), p("Non mesurée : le modèle n'est pas encore entraîné.")]),
    *([p(f"<b>Voitures intactes.</b> Sur {whole['test']['intactes']} photos de voitures sans dommage (Kaggle), jamais utilisées pour le réglage, "
         f"{fr(whole['montrer']['fausses_alertes_pct'])} % donnent une fausse alerte au seuil d'affichage (0,55). Le calcul proposait "
         f"{fr(whole['payer']['seuil'], 2)} pour payer sans humain, soit {fr(whole['payer']['fausses_alertes_pct'])} % de fausses alertes ; nous gardons "
         f"0,70, qui en donne {fr(next(x['fausses_alertes_pct'] for x in whole['courbe'] if x['seuil'] == 0.7))} %. Les photos abîmées de ce jeu sont trop "
         "peu nombreuses et trop petites pour mesurer la détection : elle est mesurée sur VehiDE.")] if whole else []),
    *([Paragraph("Transcription vocale", H2),
       p(f"{sound['modele']}, {sound['enregistrements']} enregistrements ({sound['source']}) : {fr(100 * sound['wer_global'])} % de mots "
         f"faux (WER), {fr(sound['secondes_moyennes'])} s par message. Ces voix lisent des phrases générales : elles ne parlent pas de sinistres. Le temps dépend du poste.")] if sound else []),
    Paragraph("Les quatre cas officiels", H2),
    table([["Cas", "Décision", "Clauses citées"],
           *[[c["claim_id"], say(c["decision"] + " / " + c["route"]), ", ".join(sorted(
               {k[-4:].upper() for k in c["citations"] if k.startswith("ev-clause-")}))]
             for c in m["cases"]]], [.25, .45, .3]),
    Paragraph("9. Exemples, erreurs et faux positifs", H1),
    *bullets("<b>Bonne décision.</b> CLM-SYN-001 : devis de 1 850 EUR moins 300 EUR de franchise, soit 1 550 EUR.",
             "<b>Bonne prudence.</b> Une panne déclarée, mais un récit qui parle d'un choc : revue humaine.",
             "<b>Faux positif possible.</b> Un client qui obtient un devis la veille de la date qu'il déclare par erreur part en revue fraude. Un humain corrige."),
    p(f"Sur {len(s['errors'])} erreurs, <b>{cautious} sont prudentes</b> : le dossier va chez un humain "
      f"au lieu d'être décidé."),
    table([["Cas", "Attendu", "Obtenu", "Nombre"],
           *[[c, say(a), ("<b>Grave :</b> " if v[0]["serious"] else "") + say(b), str(len(v))]
             for (c, a, b), v in err.items()]], [.34, .26, .28, .12]),
    p(f"<b>{s['serious_errors']} erreur grave sur {abl['resultats']['Système complet']['automatiques']} décisions automatiques</b>, "
      "publiée telle quelle. Elle vient d'une légende : notre règle voyait le mot « dent » (bosse, en anglais) dans « accident ». "
      "C'est corrigé depuis ; nous gardons le score mesuré avant. Le rappel baisse surtout quand une photo ou un devis emploie des "
      "mots inconnus du moteur."),
    Paragraph("Ce que chaque partie apporte (ablation)", H2),
    p("On retire une partie à la fois, sur le même jeu. Une erreur grave est une décision automatique prise "
      "là où il fallait un humain."),
    table([["Version", "Décisions justes", "Erreurs graves"],
           *[[k, f"{v['decision']} sur {abl['dossiers']}", f"<b>{v['graves']}</b>" if v["graves"] else "0"]
             for k, v in abl["resultats"].items()]], [.5, .28, .22]),
    p("Le contrôle à trois niveaux est la protection la plus forte : face à un arbitre qui paie à tort, "
      "il ramène les erreurs graves au niveau du système complet."),
    picture("../results/figures/risque.png", W * .8),
    *([p(f"Risque et couverture : sur les {risk['validation'][0]['n']} dossiers de réglage, refuser davantage de dossiers n'apporte rien, "
         f"car aucune décision automatique n'y est fausse. Sur les {risk['test']['n']} du test, {fr(100 * risk['test']['coverage'])} % sont décidés "
         f"automatiquement, avec {fr(100 * risk['test']['risk'])} % d'erreur.")] if risk else []),
    p("Notre version, en rouge, ne cherche pas à tout automatiser : elle garde le risque au plus bas."),
    Paragraph("Tests adverses", H2),
    table([["Attaque", "Comportement"],
           ["Ordre caché dans un devis", "Ignoré : la décision et le montant ne changent pas"],
           ["Citation inventée", "Rejetée, second essai, puis revue humaine"],
           ["Photo ou devis déjà utilisé dans un autre dossier", "Revue fraude"],
           ["Client qui demande le dossier d'un autre", "Refusé par le serveur"],
           ["Arbitre qui tente d'ouvrir un fichier", "Accès bloqué, revue humaine"],
           ["Dossier hors automobile", "Revue humaine"],
           ["Âge ou nom du client modifié", "Même décision"]], [.45, .55]),
    Paragraph("10. Coût et limites", H1),
    p("Coût d'appel à un modèle : 0 EUR, car tout fonctionne en local. Le coût du poste et du temps "
      "humain n'est pas compté."),
    *bullets("Les dessins du kit sont lus par leur description : ce n'est pas de la vision. Sans modèle installé, une vraie photo part en revue humaine.",
             "Le jeu de test est synthétique et écrit par l'équipe : séparé, mais pas indépendant.",
             "Le moteur reconnaît des mots. Une formulation inconnue réduit le nombre de décisions automatiques.",
             "Le niveau 3 vérifie des faits et des calculs. Il ne comprend pas le langage.",
             "Le blocage de l'arbitre évite les erreurs. Il n'arrête pas un programme malveillant.",
             "Les comptes sont faits pour une démonstration locale, sans HTTPS.",
             "La vision signale un dommage et son type. Elle ne dit pas quelle pièce est touchée, car VehiDE ne l'annote pas, et la gravité affichée n'est pas mesurée.",
             *([] if sound else ["La qualité de la transcription audio n'est pas mesurée."])),
    Paragraph("11. Difficultés et améliorations", H1),
    *bullets("<b>Mesurer honnêtement.</b> Le premier jeu donnait 100 % après correction. Seul un nouveau jeu a montré la vraie performance.",
             "<b>Arbitrer entre prudence et automatisation.</b> Nous avons choisi la prudence.",
             "<b>Ensuite :</b> faire écrire le jeu de test par une autre équipe, et tester sur de vrais dossiers."),
    Paragraph("12. Reproduire", H1),
    p("<font face='Courier' size='9'>pip install -r requirements.txt<br/>python -m uvicorn backend.main:app<br/>"
      "python -m pytest -q<br/>python -m evaluation.run_eval</font>"),
]


def foot(c, d):
    c.saveState()
    c.setFont("Helvetica", 8)
    c.setFillColor(colors.HexColor("#777b94"))
    c.drawString(2 * cm, 1.1 * cm, "VeriClaim, données synthétiques, assureur fictif")
    c.drawRightString(A4[0] - 2 * cm, 1.1 * cm, str(d.page))
    c.restoreState()


out = ROOT / "rapport/Rapport_VeriClaim.pdf"
SimpleDocTemplate(str(out), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                  bottomMargin=2 * cm, title="Rapport VeriClaim", author=team["equipe"]).build(
    story, onFirstPage=foot, onLaterPages=foot)
print("Rapport écrit." + (" Complétez rapport/equipe.json puis relancez." if todo else ""))
