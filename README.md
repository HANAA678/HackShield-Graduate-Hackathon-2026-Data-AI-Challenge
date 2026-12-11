# VeriClaim : chaque décision porte sa preuve

## **🎬 Vidéo de démonstration**

**▶️ [Regarder la démo de VeriClaim](https://drive.google.com/file/d/1LArQjHEf4GA8oJ4sZsGFH1k1Uw5zsXCY/view?usp=sharing)**

---
Prototype du HackShield Graduate Hackathon 2026. Il lit un dossier de sinistre automobile (formulaire, photos, devis), en tire des preuves, cherche les contradictions et propose une décision qui cite ses preuves. Au moindre doute, un humain décide.

## Installer et lancer

Sous Windows : double-cliquer sur `lancer.bat`. Ou, dans PowerShell :

    py -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python -m uvicorn backend.main:app

Puis ouvrir http://127.0.0.1:8000. **Les mots de passe de démonstration** (`client1`, `client2`, `gestionnaire`) sont créés au premier lancement : ils s'affichent dans le terminal et dans `comptes-demo.txt`. Pour essayer sans connexion, créer un fichier `.env` contenant `VERICLAIM_AUTH=0`.

Sous macOS ou Linux : `bash lancer.sh`.

Versions exactes testées (Python 3.13) : `requirements-testees.txt`.

## Vérifier en cinq minutes

Serveur lancé, `python -m tools.charger_demo` dépose huit dossiers prêts à examiner.

| À vérifier | Commande ou écran |
| --- | --- |
| Tests automatiques (445) | `python -m pytest -q` |
| Quatre cas officiels | [results/cas-officiels](results/cas-officiels) : décision, registre et lettre |
| Mesures | `python -m evaluation.run_eval` puis [results/metrics.json](results/metrics.json) |
| Arbitre aveugle | `python -m pytest -q tests/test_blind_arbiter.py` |
| Citation inventée rejetée | Gestionnaire, un dossier, « Traçabilité », onglet Laboratoire |
| Courbes et comparaisons | `pip install -r requirements-eval.txt` puis `python -m evaluation.figures` |
| Ablation, RAG, OCR | `python -m evaluation.ablation`, `python -m evaluation.rag_eval`, `python -m evaluation.ocr_eval` |
| Rapport | [rapport/Rapport_VeriClaim.pdf](rapport/Rapport_VeriClaim.pdf) |

## Résultats

| Cas officiel | Décision | Route | Clauses |
| --- | --- | --- | --- |
| CLM-SYN-001 | Pris en charge, 1 550 € | Automatique | C-01, C-05 |
| CLM-SYN-002 | Indéterminé | Revue humaine | C-03 |
| CLM-SYN-003 | Indéterminé | Revue fraude | C-01, C-04 |
| CLM-SYN-004 | Non couvert | Automatique | C-02 |

| Sur 328 dossiers de test séparés | Version V16 | Version finale |
| --- | --- | --- |
| Décisions justes | 247 (75,3 %) | **313 (95,4 %)** |
| Bonne orientation | 223 (68,0 %) | **310 (94,5 %)** |
| Décisions automatiques à tort | 22 | **1** |
| Fraude : précision, rappel | 100 %, 61,3 % | **100 %, 95,2 %** |

Une erreur est grave : notre règle lisait « dent » dans « accident ». Elle est corrigée depuis, mais nous gardons le score mesuré avant. Les autres sont prudentes : le dossier va chez un humain. Recherche de fuites (`python -m evaluation.leakage`) : aucun dossier commun entre réglage et test, mais 17 phrases identiques ou très proches ; sans elles, le score est de 92,1 %. Aucune des 1 320 décisions truquées n'a été acceptée. Le jeu est synthétique et écrit par nous : 95 % ici ne promet pas 95 % ailleurs.

| Modèles, sur données publiques | Résultat |
| --- | --- |
| Vision : YOLO11n, 1 152 photos de test VehiDE | mAP50 0,44, précision 0,57, rappel 0,41 |
| Vision au seuil de 0,55 | 45,3 % des photos abîmées trouvées, 12,5 % de fausses alertes sur des zones saines |
| Fraude : LightGBM, choisi sur la validation, 2 313 dossiers de test | aire ROC 0,82, F1 0,24 ; étude séparée, hors décision |
| Vision : 164 photos de voitures intactes (Kaggle) | 1,8 % de fausses alertes à 0,55 ; 0 % à 0,70, seuil pour payer |
| Voix : Whisper small, 50 enregistrements FLEURS | 14,2 % de mots faux (WER), environ 11 s par message sur Colab |
| Clauses, 26 questions : hybride / BM25 + MiniLM / BM25 + E5 | bonne clause en premier 50 % / 61,5 % / 69,2 % |

Les règles sont figées (`evaluation/frozen.json`) avant l'écriture du jeu de test, et une seule a été corrigée depuis la mesure (plus un renvoi humain pour les messages vocaux mal entendus). Les onze tests précédents, dont les erreurs ont servi au réglage, sont publiés dans `results/history`, même les moins bons.

Dans la démonstration, `client1` possède les contrats 001 et 002, `client2` les 003 et 004.
## **🏗️ Architecture**

```mermaid
flowchart TD
    A["Espace client : formulaire, photos, devis, audio"] --> B["Vérification du dossier : champs, types de fichiers, contrat du client"]
    B --> C1["Formulaire"]
    B --> C2["Photos : YOLO11n"]
    B --> C3["Devis et PDF : RapidOCR"]
    B --> C4["Audio : Whisper"]
    C1 --> D["Registre des preuves : chaque preuve a un numéro et une source"]
    C2 --> D
    C3 --> D
    C4 --> D
    D --> E1["Contrat : recherche des clauses"]
    D --> E2["Risques : signaux de fraude"]
    D --> E3["Cohérence : contradictions entre pièces"]
    E1 --> F["Moteur de décision : ne voit que les preuves"]
    E2 --> F
    E3 --> F
    F --> G["Contrôle à 3 niveaux : structure, existence des preuves, justification"]
    G -- "rejet" --> F
    G --> H1["Traitement automatique"]
    G --> H2["Examen par un gestionnaire"]
    G --> H3["Vérification approfondie"]
    H1 --> I["Lettre au client et suivi en temps réel"]
    H2 --> I
    H3 --> I
```

Le détail complet est dans [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
## Comment ça marche

Voir [l'architecture](docs/ARCHITECTURE.md), [la matrice de conformité](docs/CONFORMITE.md) et [les corrections](docs/AUDIT.md).

- **Déterministe :** orchestration, extraction, contrat (BM25 et n-grammes), fraude, décision, calcul du montant, contrôle des citations.
- **Probabiliste, facultatif :** vision (YOLO), audio (Whisper) et PDF scannés (RapidOCR).
- **Format :** `citations` contient des preuves `ev-...` et des clauses `C-...`. `fraud.assessed = false` signale un score inconnu, car le schéma impose un nombre.

## Activer les photos, l'audio et les PDF scannés (facultatif)

Le modèle de vision est fourni (`models/vision.pt`). Il suffit de lancer :

    pip install -r requirements-ia.txt
    python -m tools.check_ia

Pour le réentraîner : `colab/VeriClaim_Vision_Colab.ipynb`, puis `python -m tools.import_colab chemin/vision_resultats.zip`.

Recherche de clauses par le sens : `python -m tools.check_ia` télécharge MiniLM, qui sert ensuite d'office (`VERICLAIM_SEMANTIC=0` dans `.env` pour le couper). Le modèle ne peut qu'ajouter une clause à examiner.

Outils de mesure : `python -m tools.tester_intactes` (photos de voitures sans dommage), `python -m tools.mesurer_latence`, `python -m tools.eval_audio` (votre voix).

Voitures intactes, voix et clauses : coller `colab/cellule_finale.py` dans Colab.

Le modèle de fraude étudié est dans `models/fraude_tabulaire.joblib`. Il n'est pas branché : ses colonnes n'existent pas dans nos dossiers. Il s'ouvre avec la version de scikit-learn de Colab. Ne chargez un fichier `.joblib` que si vous connaissez son auteur.

Étude de fraude sur 15 420 dossiers publics : coller `colab/cellule_fraude.py` dans Colab.

Les PDF scannés marchent alors aussi : essayer `demo/devis-scanne.pdf`. Un montant lu par OCR doit coïncider avec le montant déclaré, sinon un humain confirme.

Sans ces dépendances, l'application fonctionne : une vraie photo ou un message vocal part en revue humaine.

## Données et licences

| Source | Usage | Licence indiquée, à vérifier |
| --- | --- | --- |
| Kit officiel | Développement et démonstration | Fournie par les organisateurs |
| `evaluation/dataset*` | Réglage et test | Dossiers fictifs de l'équipe |
| Fraude véhicule, `shivamb` (Kaggle) | Étude de fraude séparée | CC0 |
| VehiDE (Kaggle) | Vision, images non incluses | Apache 2.0 |
| `anujms/car-damage-detection` (Kaggle) | Voitures intactes, images non incluses | À vérifier |
| FLEURS, français (Google) | Mesure de la voix, sons non inclus | CC BY 4.0 |
| RapidOCR | PDF scannés, facultatif | Apache 2.0 |
| Ultralytics YOLO | Vision, facultatif | AGPL-3.0 |
