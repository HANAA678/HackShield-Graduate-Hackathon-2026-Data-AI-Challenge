# Audit et corrections

| Défaut trouvé | Correction |
| --- | --- |
| L'arbitre retirait en silence les citations absentes du registre | Il ne conclut plus sans les preuves nécessaires ; toute citation fausse est rejetée |
| Seule l'existence des citations était vérifiée | Contrôle à trois niveaux |
| Le schéma officiel n'était contrôlé que dans les tests | Contrôlé à l'exécution, avant l'arbitre |
| Doublons et confiances aberrantes non détectés par le registre | Refus motivé, et dossier transmis à un humain |
| Un contrat sans période était traité comme valable | Revue humaine. **Le dossier CLM-DEMO-001 passe donc de « pris en charge » à « revue humaine »** |
| Une image non reconnue était comptée comme un dommage | Elle est déclarée inexploitable |
| « 2.340,00 » faisait échouer la lecture du devis | Formats français acceptés |
| Le montant pouvait absorber des chiffres de la ligne suivante | Lecture limitée à la ligne |
| L'isolation de l'arbitre reposait sur la confiance | Accès aux fichiers et au réseau bloqués à l'exécution |
| Le « faux arbitre » de test partageait un état entre requêtes | Un état par test |
| La source indiquait `claims.json` même pour un dépôt client | Origine réelle indiquée |
| Le taux d'exactitude affiché portait sur les cas de développement | Il porte sur un jeu séparé |
| Une seule contradiction n'envoyait pas en revue fraude (C-04) | Un seul signal atteint le seuil |
| Le récit du client n'était pas lu : panne après un choc refusée automatiquement | Récit lu par des règles ; en cas de doute, revue humaine |
| La zone du devis n'était pas comparée à la photo | Contradiction détectée, revue fraude |
| Devis à plusieurs totaux, ou sans date, accepté | Revue humaine |
| Date ou montant déclaré invalide | `invalid_input` |

Deux tests existants ont changé d'attente, à cause de CLM-DEMO-001 : `test_lecture` et `test_assistant`.
