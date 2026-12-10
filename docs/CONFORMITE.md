# Matrice de conformité

| Exigence officielle | Où | Vérifié par |
| --- | --- | --- |
| Quatre cas officiels | `orchestrator.py` | `test_cases.py` |
| EvidenceStore conforme au schéma | `evidence.py` | `test_evidence_store.py` |
| Arbitre exécuté sans les pièces | `guard.py`, `arbiter.py` | `test_blind_arbiter.py` |
| Citation inexistante rejetée | `citations.py` | `test_citation_validation.py` |
| La preuve soutient la conclusion | `citations.py`, niveau 3 | `test_citation_validation.py` |
| Clauses issues du contrat fourni | `contract.py`, niveau 2 | `test_citation_validation.py` |
| Cinq états d'erreur | `errors.py`, `orchestrator.py` | `test_perturbations.py` |
| Pas d'accusation de fraude | `arbiter.py`, niveau 3 | `test_piece_manquante_n_est_pas_une_fraude` |
| Test perturbé, état exploitable | `evidence_lab.py`, `simulate.py` | `test_evidence_perturbations.py` |
| Mesures sur des cas séparés | `evaluation/` | `results/metrics.json` |
| Multimodalité : formulaire et document | `form.py`, `pdf.py` | `test_cases.py` |
| Multimodalité : image | `image.py`, `vision.py` | **Partiel** : dessins lus par leur description ; vraies photos si le modèle est installé |
| Audio | `audio.py`, `speech.py` | **Partiel** : facultatif, si Whisper est installé |
| Contradictions entre pièces | `audit.py`, `reading.py` | `test_multimodal.py` |
| Rapport PDF | `rapport/` | `python -m tools.build_report` |
| Vérification sémantique NLI | `citations.py` | **Non** : aucun modèle installé, et l'interface le dit |
| Accords et conflits entre preuves | `links.py` | `test_v20.py` |
| Qualité des photos | `media.py` | `test_v20.py` |
| Droits d'accès client et gestionnaire | `auth.py` | `test_auth.py` |
| Recherche de clauses mesurée | `rag.py` | `results/rag.json` |
