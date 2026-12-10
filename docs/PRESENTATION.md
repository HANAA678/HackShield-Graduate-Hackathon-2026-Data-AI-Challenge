# Présentation : 7 minutes

**Avant :** lancer l'application, se connecter avec le compte gestionnaire (mot de passe dans `comptes-demo.txt`), préparer CLM-SYN-001.

| Temps | Écran | À dire |
| --- | --- | --- |
| 0:00 | Accueil | « Un gestionnaire croise quatre documents à la main. VeriClaim le fait, et chaque mot de sa décision mène à une preuve. » |
| 0:40 | CLM-SYN-001, le tableau | « À gauche, les pièces. Au milieu, les preuves : c'est tout ce que l'arbitre voit. À droite, la décision : 1 850 moins 300, donc 1 550 euros. » |
| 2:00 | Traçabilité, cliquer sur le devis | « Le document, l'extrait, l'empreinte du fichier, et le rôle de la preuve. » |
| 3:00 | CLM-SYN-003 | « Le montant vaut 5 fois le devis, et le devis date d'avant l'accident. Le système n'accuse pas : un humain vérifie. » |
| 4:00 | Laboratoire, « Citer une preuve inexistante » | « On attaque notre propre arbitre. La preuve inventée est rejetée, et le dossier va chez un humain. » |
| 5:00 | Évaluation | « 328 dossiers écrits après le gel des règles : 313 décisions justes, et une erreur grave que nous publions. Sans notre contrôle, un arbitre fautif en ferait 144. » |
| 6:20 | Évaluation | « Nos limites : le jeu de test est de nous, et le moteur reconnaît des mots sans comprendre le langage. » |

## Questions du jury

**Déterministe ou probabiliste ?** Toute la décision est déterministe. Seules la vision, l'audio et l'OCR, facultatifs, sont probabilistes.

**Comment l'arbitre est-il aveugle ?** Il ne reçoit que les preuves, sans nom de fichier. Pendant qu'il décide, ouvrir un fichier ou le réseau est bloqué. Un test le prouve.

**Comment détectez-vous une citation inventée ?** Chaque identifiant est cherché dans le registre. Absent : la décision est rejetée, on réessaie une fois, puis un humain reprend.

**Qui va chez un humain ?** Pièce manquante ou illisible, contradiction, contrat hors période, doute sur le récit, réponse invalide de l'arbitre.

**Qu'avez-vous mesuré, et pas mesuré ?** Mesuré : décisions, routes, fraude, citations, temps. Mesuré aussi : la vision, sur 1 152 vraies photos (mAP50 de 0,44). la voix, sur 50 enregistrements publics (14,2 % de mots faux), et 164 voitures intactes. Pas mesuré : de vrais dossiers.

**95 %, est-ce fiable ?** C'est un jeu fictif écrit par nous, donc pas une preuve pour de vrais dossiers. Nos onze tests précédents sont publiés, de 77 % à 99 %. Nous avons préféré la prudence : une photo mal comprise va chez un humain. Le chiffre le plus utile est l'effet du contrôle : 144 erreurs graves sans lui, 1 avec.

**Pourquoi pas de grand modèle de langage ?** Une décision d'assurance doit être reproductible et vérifiable. Ici, deux exécutions donnent la même décision.

**Pourquoi pas d'apprentissage automatique pour la fraude ?** Nous l'avons testé sur 15 420 dossiers publics : le modèle choisi sur la validation, LightGBM, obtient une aire ROC de 0,82, mais environ trois alertes sur quatre sont fausses. Et ses colonnes n'existent pas dans nos dossiers. Nous gardons donc les règles, qui s'expliquent.

**L'OCR peut-il se tromper ?** Oui : 2 montants faux sur 40 scans simulés, tous très dégradés, malgré trois lectures. C'est pour cela qu'un montant lu par OCR doit coïncider avec le montant déclaré.
