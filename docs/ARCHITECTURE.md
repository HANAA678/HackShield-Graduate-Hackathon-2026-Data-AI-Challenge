# Architecture de VeriClaim

```mermaid
flowchart TD
  P[Dossier : formulaire, photos, devis, audio] --> V[Validation et classification]
  V --> O{{Orchestrateur, code Python}}
  O --> F[Agent formulaire] & I[Agent image] & D[Agent devis] & A[Agent audio]
  F & I & D & A --> R[EvidenceRegistry : contrôle à l'entrée]
  R -->|preuve refusée| J[(Preuves rejetées)]
  R --> C[Contrat, BM25] & X[Fraude, règles]
  C --> R
  R & X --> U[Auditeur de cohérence]
  U --> S[Scellement : schéma JSON officiel]
  S -->|vue aveugle, sans nom de fichier| B[Arbitre]
  B --> K{Contrôle à 3 niveaux}
  K -->|rejet, 2 essais au plus| B
  K -->|toujours rejeté| H[Revue humaine]
  K -->|valide| E[Décision et lettre]
  E --> H
```

| Module | Rôle |
| --- | --- |
| `backend/evidence.py` | Registre de preuves : ajout contrôlé, doublons, schéma officiel, JSON, empreintes |
| `backend/citations.py` | Contrôle des décisions à trois niveaux, tentatives, journal des rejets |
| `backend/counterfactual.py`, `recovery.py` | « Et si ? » et demande de pièces |
| `backend/prints.py` | Pièces déjà utilisées |
| `backend/auth.py` | Comptes, sessions et droits |
| `backend/rag.py` | Recherche hybride de clauses |
| `backend/semantic.py` | Recherche de clauses par le sens, facultative |
| `backend/links.py` | Accords et conflits entre les preuves |
| `backend/media.py` | Photo trop sombre, trop claire ou floue : refusée |
| `backend/reading.py` | Lecture par règles du récit, du message vocal et du devis |
| `backend/vision.py`, `speech.py`, `ocr.py` | Photos, audio et PDF scannés, si les modèles sont installés |
| `backend/guard.py` | Bloque fichiers et réseau pendant que l'arbitre décide |
| `backend/quality.py` | Moniteur de qualité et complétude |
| `backend/trace.py` | Fiche de chaque preuve, du document à la décision |
| `backend/evidence_lab.py` | Onze attaques contre le vrai moteur |
| `evaluation/` | Gel des règles, jeu de test séparé, mesures |

## Où sont les métadonnées d'audit ?

Dans `Case.audit`, **hors** de l'EvidenceStore. Deux raisons : le contrat JSON officiel reste intact, et l'arbitre ne voit ni nom de fichier, ni empreinte. Un champ inconnu reste vide, par exemple la zone d'image tant qu'aucun modèle de vision n'est installé.

## Les trois niveaux

1. **Structure** : format, types, route et montant cohérents, score identique au registre.
2. **Références** : chaque preuve existe dans ce dossier ; chaque clause vient d'une preuve `contract`.
3. **Justification** : garantie, période, dommage, devis et franchise prouvés ; calcul refait ; contradictions citées ; aucune preuve hors sujet ; aucune clause ni montant inventé dans l'explication.

## Complétude

`éléments présents / éléments attendus`. Neuf éléments pour une collision, six pour une panne. Ce n'est ni un score de fraude, ni une probabilité.
