"""Lecture de textes courts (récit, message vocal, devis) par règles, en français et en anglais.

Ce n'est pas de la compréhension du langage. Quand le texte est ambigu, on répond « inconnu » :
la suite du traitement ne devine jamais."""
import re
import unicodedata

MONTHS = {m: i for i, m in enumerate(
    "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre".split(), 1)}
CRASH = (r"(?:choc|collision|accident|accroch\w*|percut\w*|heurt\w*|cogn\w*|embouti\w*|tampon\w*|"
         r"carambolage|frott\w*|percuss\w*|aquaplan\w*|quitte la route|sortie de route|impact|crash\w*|collided|bump\w*|rear[- ]ended|"
         r"ray[ee]e?s? par|derap\w*|perdu le controle|tonneau|fosse|rentree?s? dans|renvers\w*|touchee?s?\b|tape[er]?\b|\bhit\b)")
BREAK = (r"\b(?:pannes?|moteur|boite(?: de vitesses| automatique)?|transmission|pompe|injection|"
         r"freins?|freinage|usure|electronique|calculateur|embrayage|surchauffe\w*|courroie|"
         r"alternateur|turbo|batterie|radiateur|demarreur|demarr\w+|pistons?|soupapes?|injecteurs?|"
         r"fuite d'huile|huile|voyant|joint de culasse|vidange|bougies?|cardan|direction assistee|"
         r"ne tourne plus|ne roule plus|s'est arretee?|calee?|hors service|"
         r"engine|battery|clutch|gearbox|breakdown|broke down|broken down|overheat\w*|"
         r"oil leak|would not start|will not start|won't start|mechanical failure)\b")
NO = r"(?:rien n'(?:a|est)|sans|pas de|pas d'|pas eu de|aucune?|ni|no|not any|without(?: any| a)?)\s+(?:\w+\s+)?"


# Le contrat ne dit rien de ces situations : un humain les examine.
UNUSUAL = "|".join((
    # vol
    r"\b(?:vole[es]?|vol (?:de|du|a)|voleurs?|derobee?s?|stolen|theft|thief)\b",
    # acte volontaire, mise en scène
    r"\b(?:volontaire\w*|intentionnel\w*|expres|deliber\w*|provoque[er]?|on purpose|simul\w*|mis en scene|faux accident|"
    r"arnaque\w*|vengeance|venger|dispute|bagarre|colere|pari|pour l'assurance|vendre|ancien(?:ne)? (?:choc|dommage|accident))\b",
    # alcool, drogue, état du conducteur
    r"\b(?:ivres?|ebriete|alcool\w*|drunk|drinking|bourree?s?|soules?|saoule?s?|drogue\w*|stupefiants?|cannabis|high on|"
    r"soiree|fete|medicaments?|endormie?|somnol\w*|asleep|malaise|telephone|portable|sms|texting)\b",
    r"\b(?:ai|as|a|avais|avait|avons|avez|avaient|ont)\s+(?:\w+\s+){0,2}bu\b",
    # permis, police, fuite, course
    r"\b(?:sans permis|pas (?:le |de |mon )?permis|permis\b.{0,15}\b(?:suspendu|retire|annule|perdu|perime|expire|invalide)|no licen[cs]e|mineure?|"
    r"police|gendarm\w*|fuyais|fuir|delit de fuite|fuite du conducteur|garde a vue|course|rodeo|racing|circuit|drift\w*)\b",
    # usage ou dommage d'un autre
    r"\b(?:sa|leur) (?:voiture|vehicule|portiere|moto)\b|\b(?:taxi|uber|livraisons?|location|loue[er]?|prete[er]?|emprunte[er]?) (?:pour|par|a|ma|mon|la)\b",
))


def unusual(text):
    return bool(re.search(UNUSUAL, plain(text)))


def plain(text):
    """Minuscules, sans accents : « Décembre » -> « decembre »."""
    t = unicodedata.normalize("NFD", (text or "").lower().replace("’", "'"))
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def incident_kind(text):
    """collision, mechanical_failure, mixed (les deux), ou None (on ne sait pas)."""
    t = plain(text)
    denied = re.search(NO + CRASH, t)
    crash = re.search(r"\b" + CRASH, re.sub(NO + CRASH, " ", t))
    broken = re.search(BREAK, t)
    if crash and broken:
        return "mixed"
    if crash:
        return None if denied else "collision"
    return "mechanical_failure" if broken else None


def dates(text, year):
    """« le 17 novembre » -> 2026-11-17. Sans année, on prend celle du formulaire."""
    out = []
    for d, m, y in re.findall(r"\b(\d{1,2})(?:er)?\s+(" + "|".join(MONTHS) + r")\b(?:\s+(\d{4}))?",
                              plain(text)):
        out.append(f"{int(y or year):04d}-{MONTHS[m]:02d}-{int(d):02d}")
    return out


SIDES = {
    "avant": r"\b(?:a l'avant|pare-?chocs? avant|aile avant|portiere avant|face avant|capot|"
             r"calandre|phares?|de face|front|bumper avant|hood|headlight)\b",
    "arriere": r"\b(?:a l'arriere|arriere|hayon|coffre|rear|trunk|tailgate)\b",
    "gauche": r"\b(?:gauche|left|(?:cote|porte|portiere) conducteur)\b",
    "droite": r"\b(?:droite?s?|right|(?:cote|porte|portiere) passager)\b",
}
PARTS = {
    "portière": r"portieres?|portes?|doors?", "aile": r"ailes?|wings?|fenders?",
    "pare-chocs": r"pare-?chocs?|bumpers?|boucliers?", "capot": r"capot|hood|bonnet",
    "hayon ou coffre": r"hayon|coffre|malle|tailgate|trunk|boot",
    "phare ou feu": r"phares?|feux?|optiques?|headlights?|lamps?",
    "rétroviseur": r"retroviseurs?|mirrors?", "vitre": r"vitres?|lunette|pare-?brise|window|windscreen",
    "calandre": r"calandre|grille", "bas de caisse": r"bas de caisse|sill",
}


def parts(text):
    """Pièces du véhicule nommées dans un texte."""
    t = plain(text)
    return [name for name, pattern in PARTS.items() if re.search(rf"\b(?:{pattern})\b", t)]


OPPOSITE = (("avant", "arriere"), ("gauche", "droite"))


def zones(text, field=False):
    """Côtés nommés. `field` : le texte vient d'un champ « zone », où « avant » est sûr."""
    t = plain(text)
    return [z for z, pattern in SIDES.items()
            if re.search(pattern, t) or field and re.search(rf"\b{z}\b", t)]


def zones_clash(a, b):
    """Vrai si les deux textes nomment, sur un même axe, des côtés opposés et aucun côté commun."""
    a, b = set(a), set(b)
    for axis in OPPOSITE:
        x, y = a & set(axis), b & set(axis)
        if x and y and not x & y:
            return True
    return False


def a_date(text):
    """Première date écrite, au format 2026-05-12, 12/05/2026 ou 12 mai 2026."""
    m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", text)
    if m:
        return m.group(0)
    m = re.search(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b", text)
    if m and 1 <= int(m.group(2)) <= 12:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    m = re.search(r"\b\d{1,2}(?:er)?\s+\w+\s+\d{4}\b", text)
    found = dates(m.group(0), "0000") if m else []
    return found[0] if found else None
