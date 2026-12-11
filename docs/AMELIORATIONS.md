# Améliorations demandées : état

| Demande | État |
| --- | --- |
| Négations (« Aucune bosse visible »), EVAL-T071 | Fait |
| Pièces du véhicule, gravité | Partiel : lues dans les descriptions ; VehiDE n'annote pas les pièces ; gravité non mesurée |
| Cadres, classes et confiance à l'écran | Fait, visible dès que `vision.pt` est installé |
| Seuil de vision, mAP, EDA, courbes d'entraînement | Prêt : section 10 du notebook |
| Fraude : photo réutilisée, devis élevé pour un dommage léger, devis différents | Fait |
| Fraude : comparaison avec l'apprentissage automatique | Fait : `results/fraude_ml.json` |
| Requêtes adaptées au dossier, recherche hybride, réordonnancement, mesures | Fait |
| Tous les documents lus, plusieurs devis, constat | Fait pour les PDF et TXT |
| OCR mesuré | Fait sur des scans simulés : `results/ocr.json` |
| Whisper, comparaison du message vocal, WER | Code prêt ; à mesurer sur le poste : `python -m tools.eval_audio` |
| Citations réelles mais hors sujet, isolation de l'arbitre | Fait |
| Contradiction ou simple manque | Fait : `audit.py` |
| Nouveau jeu de test, règles figées, avant et après, courbes | Fait : 328 dossiers |
| Comptes, droits, isolation entre assurés, contrôle des fichiers | Fait |
| Embeddings (MiniLM, E5) | Fait, facultatif : `semantic.py`. Mesurés sur Colab, meilleurs que notre hybride |
| XGBoost, LightGBM, CatBoost | Étude séparée : `colab/cellule_fraude.py`. Pas branché : les colonnes ne sont pas dans nos dossiers |
| NLI | Non |
| Accords et conflits entre preuves | Fait : `links.py` |
| Qualité des photos | Fait : `media.py` |
| « Et si ? » : ce qui changerait la décision | Fait : `counterfactual.py` |
| Demande automatique des pièces manquantes | Fait : `recovery.py` |
| Photo recompressée ou devis déjà utilisé | Fait : `prints.py` (dHash et SHA-256) |
| OCR lu trois fois | Fait : montants faux de 5 à 2 sur 40 scans simulés |
| Étude d'ablation | Fait : `results/ablation.json` |
| Photo prise avant le sinistre (date EXIF) | Fait : revue fraude |
| Vision : deux seuils, 0,55 pour montrer, 0,70 pour payer | Fait |
| Une photo ratée ne bloque plus les autres | Fait |
| Devis annulé, avoir, autre devise, montant négatif, date trop tardive | Fait : revue humaine |
| Légende de dessin avec un mot inconnu | Fait : revue humaine |
| Récit de vol, d'alcool ou d'acte volontaire | Fait : revue humaine |
| Dépôt en direct : chaque étape de l’analyse s’affiche dès qu’elle avance (flux SSE, `POST /claims/live`) | Fait. Même décision qu’avant, test `tests/test_live.py` |
| Vue gestionnaire : « Prochaine action », chiffres clés (déclaré, devis, franchise, proposition), écart et incohérences ; vocabulaire métier (`frontend/labels.js`) ; démonstration du jury déplacée dans Évaluation ; légende du graphe ; textes de l’ancienne maquette corrigés | Fait, affichage seulement : décisions, règles et API inchangées |
| Page Dossier en onglets métier (Vue d’ensemble, Pièces contrat et décision, Preuves et traçabilité, Dossiers similaires, Tester la décision) ; filtre des dossiers (à traiter, incomplets, alertes, automatiques) ; filtres rapides des preuves ; citations affichées en clair ; page Évaluation : onglet « Vue d’ensemble » lu depuis `GET /metrics` | Fait, affichage seulement : décisions, règles, métriques et API inchangées |
