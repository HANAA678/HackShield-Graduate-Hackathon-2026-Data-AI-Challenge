"""Contrats synthétiques et questions, pour mesurer la recherche de clauses seule.

RÉGLAGE : contrat officiel et contrat A. TEST : contrats B et C, écrits ensuite."""
A = {"A-1": ("Vol du véhicule", "Le vol est garanti si une plainte est déposée sous 48 heures et si toutes les clés sont remises."),
     "A-2": ("Bris de glace", "Le remplacement du pare-brise et des vitres latérales est pris en charge sans franchise."),
     "A-3": ("Conducteur non désigné", "Une franchise majorée s'applique quand le conducteur ne figure pas au contrat."),
     "A-4": ("Alcool et stupéfiants", "Aucune indemnité n'est versée si le conducteur dépasse le taux d'alcool légal."),
     "A-5": ("Véhicule de remplacement", "Une voiture de prêt est fournie pendant sept jours après un accident garanti."),
     "A-6": ("Délai de déclaration", "L'assuré déclare le sinistre dans les cinq jours ouvrés."),
     "A-7": ("Valeur à neuf", "Un véhicule de moins de douze mois est indemnisé à son prix d'achat."),
     "A-8": ("Catastrophes naturelles", "Les inondations et tempêtes sont couvertes après publication d'un arrêté.")}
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
OFF = [("Mon accident est-il couvert par la garantie collision ?", "C-01"), ("Panne de moteur sans choc", "C-02"),
       ("Le devis manque dans le dossier", "C-03"), ("Contradictions entre la date et le devis", "C-04"),
       ("Quelle franchise retirer du montant ?", "C-05"), ("engine broke with no impact", "C-02"),
       ("photo manquante, quelle preuve fournir", "C-03"), ("Le client est-il fraudeur ?", "C-04")]
QA = [("On m'a volé ma voiture", "A-1"), ("Mon pare-brise est fissuré", "A-2"), ("Mon fils conduisait", "A-3"),
      ("J'avais bu de l'alcool", "A-4"), ("Puis-je avoir une voiture de prêt ?", "A-5"),
      ("Combien de jours pour déclarer ?", "A-6"), ("Ma voiture neuve a six mois", "A-7"),
      ("Ma voiture a été inondée", "A-8")]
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


def docs(d):
    return [{"id": k, "title": t, "text": x} for k, (t, x) in d.items()]
