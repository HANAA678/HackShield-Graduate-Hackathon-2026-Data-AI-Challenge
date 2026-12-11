# ![VeriClaim : chaque décision porte sa preuve](https://img.shields.io/badge/VeriClaim%20%3A%20chaque%20d%C3%A9cision%20porte%20sa%20preuve-00008F?style=for-the-badge)

## ![🎬 Vidéo de démonstration](https://img.shields.io/badge/%F0%9F%8E%AC%20Vid%C3%A9o%20de%20d%C3%A9monstration-00008F?style=for-the-badge)

**▶️ [Regarder la démo de VeriClaim](https\://drive.google.com/file/d/1LArQjHEf4GA8oJ4sZsGFH1k1Uw5zsXCY/view?usp=sharing)**

## 👥 Équipe DUOMIND

| Membre | E-mail | GitHub |
|---|---|---|
| Hanaa KACHOUB | hanaa.kachoub@gmail.com | [@HANAA678](https://github.com/HANAA678) |
| Afrae HASSOUAN | afraex2002@gmail.com | [@afr9eta](https://github.com/afr9eta) |
---
Prototype du HackShield Graduate Hackathon 2026. Il lit un dossier de sinistre automobile (formulaire, photos, devis), en tire des preuves, cherche les contradictions et propose une décision qui cite ses preuves. Au moindre doute, un humain décide.

## ![Installer et lancer](https://img.shields.io/badge/Installer%20et%20lancer-2563EB?style=for-the-badge)

Sous Windows : double-cliquer sur `lancer.bat`. Ou, dans PowerShell :

    py -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python -m uvicorn backend.main:app

Puis ouvrir http\://127.0.0.1:8000. **Les mots de passe de démonstration** (`client1`, `client2`, `gestionnaire`) sont créés au premier lancement : ils s'affichent dans le terminal et dans `comptes-demo.txt`. Pour essayer sans connexion, créer un fichier `.env` contenant `VERICLAIM_AUTH=0`.

Sous macOS ou Linux : `bash lancer.sh`.

Versions exactes testées (Python 3.13) : `requirements-testees.txt`.

## ![Vérifier en cinq minutes](https://img.shields.io/badge/V%C3%A9rifier%20en%20cinq%20minutes-0F766E?style=for-the-badge)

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

## ![Résultats](https://img.shields.io/badge/R%C3%A9sultats-15803D?style=for-the-badge)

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
## ![🏗️ Architecture](https://img.shields.io/badge/%F0%9F%8F%97%EF%B8%8F%20Architecture-00008F?style=for-the-badge)

```mermaid
flowchart TB
    subgraph L1["① Entrée — Espace client et gestionnaire"]
        U1["👤 Assuré<br/>Formulaire · Photos · Devis · Audio"]
        U2["🧑‍💼 Gestionnaire<br/>Revue humaine"]
        API["FastAPI · Sessions par rôle<br/>Flux temps réel SSE"]
    end

    subgraph L2["② Contrôle d'entrée"]
        V["Validation du dossier<br/>Champs · Types de fichiers · Contrat du client<br/>Rejet : invalid_input"]
    end

    subgraph L3["③ Extraction multimodale"]
        X1["📝 Formulaire<br/>Lecture des champs"]
        X2["📷 Photos<br/>YOLO11n · seuil 0,55 / 0,70"]
        X3["📄 Devis et PDF<br/>RapidOCR · score ≥ 0,75"]
        X4["🎙️ Audio<br/>faster-whisper small"]
    end

    subgraph L4["④ Registre des preuves"]
        ES[("EvidenceStore<br/>1 preuve = 1 numéro + sa source<br/>Registre scellé")]
    end

    subgraph L5["⑤ Analyse"]
        A1["📑 Contrat<br/>BM25 + MiniLM<br/>Clauses citées"]
        A2["⚠️ Risques<br/>Indice heuristique · seuil 0,60<br/>Jamais une accusation"]
        A3["🔗 Cohérence<br/>Contradictions entre pièces"]
    end

    subgraph L6["⑥ Décision"]
        D["⚖️ Moteur de décision aveugle<br/>Ne voit que les preuves"]
        C{"Contrôle à 3 niveaux<br/>Structure · Existence · Justification"}
    end

    subgraph L7["⑦ Orientation"]
        R1["✅ Traitement automatique"]
        R2["👁️ Examen par un gestionnaire"]
        R3["🔍 Vérification approfondie"]
    end

    OUT["✉️ Lettre au client · Suivi du dossier · Traçabilité"]

    U1 --> API --> V
    V --> X1 & X2 & X3 & X4
    X1 & X2 & X3 & X4 --> ES
    ES --> A1 & A2 & A3
    A1 & A2 & A3 --> D --> C
    C -- "rejet : 2e essai" --> D
    C -- "valide" --> R1 & R2 & R3
    R2 & R3 --> U2
    R1 & U2 --> OUT

    classDef entry fill:#E8EDFF,stroke:#00008F,color:#00008F
    classDef ctrl fill:#FFF4D6,stroke:#B8860B,color:#4A3500
    classDef extract fill:#E6F7F1,stroke:#0F7B5F,color:#0B4D3B
    classDef store fill:#00008F,stroke:#00008F,color:#FFFFFF
    classDef analyse fill:#F3E8FF,stroke:#6B21A8,color:#3B0764
    classDef decide fill:#FDE8EA,stroke:#C8102E,color:#7A0A1C
    classDef route fill:#FFFFFF,stroke:#00008F,color:#00008F
    class U1,U2,API entry
    class V ctrl
    class X1,X2,X3,X4 extract
    class ES store
    class A1,A2,A3 analyse
    class D,C decide
    class R1,R2,R3,OUT route
```

> **Principes** : chaque information est une preuve numérotée et traçable · la décision ne s'appuie que sur ces preuves · toute décision est contrôlée avant d'être acceptée · au moindre doute, un humain décide.

Le détail complet est dans [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
## ![Comment ça marche](https://img.shields.io/badge/Comment%20%C3%A7a%20marche-6D28D9?style=for-the-badge)

Voir [l'architecture](docs/ARCHITECTURE.md), [la matrice de conformité](docs/CONFORMITE.md) et [les corrections](docs/AUDIT.md).

- **Déterministe :** orchestration, extraction, contrat (BM25 et n-grammes), fraude, décision, calcul du montant, contrôle des citations.
- **Probabiliste, facultatif :** vision (YOLO), audio (Whisper) et PDF scannés (RapidOCR).
- **Format :** `citations` contient des preuves `ev-...` et des clauses `C-...`. `fraud.assessed = false` signale un score inconnu, car le schéma impose un nombre.

## ![Activer les photos, l'audio et les PDF scannés (facultatif)](https://img.shields.io/badge/Activer%20les%20photos%2C%20l%27audio%20et%20les%20PDF%20scann%C3%A9s%20%28facultatif%29-B45309?style=for-the-badge)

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

## ![Données et licences](https://img.shields.io/badge/Donn%C3%A9es%20et%20licences-475569?style=for-the-badge)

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
