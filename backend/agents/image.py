"""Agent image.
Dessins SVG du challenge : lecture de leur description (ce n'est PAS de la vision).
Vraies photos : modèle YOLO entraîné sur VehiDE, s'il est installé (models/vision.pt)."""
import re
from .. import reading, vision
from ..errors import AgentError, ExtractionFailed, LowQuality
from ..evidence import sha256_file
from ..ingest import IMAGES, files_of
from ..models import Evidence

# nom de fichier -> (identifiant si dommage, identifiant sinon, zone)
VIEWS = {
    "damage-left-side": ("ev-image-left-side-damage", "ev-image-left-side-clear",
                         "portiere avant gauche"),
    "damage-front-bumper": ("ev-image-front-bumper-damage", "ev-image-front-bumper-clear",
                            "pare-chocs avant"),
    "damage-rear-view": ("ev-image-rear-view-damage", "ev-image-rear-view-clear", "arriere"),
}
# Gravité indicative, d'après les mots de la description ou la classe du modèle. Non mesurée.
MINOR = r"eraf|\bray(?:ee?s?|ures?)|griff|frott|trace de|scratch|scuff|egratign"
SEVERE = (r"arrach|detach|decoll|en eclats|sectionn|demoli|pulveris|detruit|ecras|perfor|fracass|explos|disloqu|morceaux|manquant|dechir|lacer|"
          r"crush|smash|shatter|torn|missing|caved in|hanging|miettes|pendant|hors d'usage")
MEDIUM = (r"zone rouge|pliss|pli(?:e|ee|es|ees)\b|heurt|amoch|defonc|coupe en|delog|vrille|dommage|degat|\bchocs?\b|impact|enfonc|boss|cass|froiss|abim|endommag|fissur|"
          r"bris(?:ee?s?)\b|plie|tordu|creve|deform|fendu|eclate|fele|gondol|voilee?\b|entaille|"
          r"deboit|ravag|ecrabouill|chiffonn|eventr|emboutie?\b|trou\b|troue|embouti|creux|marque|decroch|desaxe|releve|ecaill|tordu|gauchi|percute|fonce dans|a refaire|a remplacer|mal en point|ebrech|accroc|ne ferme plus|ne tient plus|fracture|"
          r"damage|\bdent(?:s|ed)?\b|crack|broken|bent\b|bump(?:s|ed)\b|loose")
HURT = f"(?:{SEVERE}|{MINOR}|{MEDIUM})"
# Négation suivie, à trois mots près, d'un mot de dommage : « Aucune bosse visible ».
CLEAR = (r"\bintact\w*|\bindemne|undamaged|bon etat|parfait etat|etat neuf|en ordre|rien a signaler|"
         r"(?:\b(?:aucun\w*|sans|pas|non|ni|jamais|no|not|without|free of|exempte? de)|\brien)"
         r"\s+(?:(?:de |d')?\w+\s+){0,3}?(?:de |d')?" + HURT + r"\w*")
# Négation ou réparation, où qu'elle soit dans la phrase.
DENY = (r"\b(?:rien|aucun\w*|jamais|sans|zero|ni|pas|no|not|never|nothing|hardly|none|without|free (?:from|of)|repare\w*|repaired|fixed|"
        r"neither|nor|nullement|invente\w*|fictif\w*|imagin\w*|pretend\w*|soi-disant|alleged\w*|inexist\w*|absen\w*|efface\w*|disparu\w*|repeinte?\w*|refaite?s?|corrige\w*|remplacee?s?|evite\w*|failli|presque|"
        r"peut-etre|pourrait|semble\w*|might|maybe|perhaps|risque\w*|exemple|suppose\w*|comme neuf\w*|ancien\w*|old)\b|n't\b|\?")
# Vocabulaire connu. Une légende qui contient un autre mot n'est pas comprise : elle ne prouve rien.
KNOWN = set("""a aile ailes along apres arriere arrieres assez au aux avant avants avec back badly baguette bas bloc bonnet
bouclier bumper caisse calandre capot car carrosserie cause caved centimetres centre ces cette clignotant coffre collision
complet complete completement conducteur corner cote cotes creusee crumpled custode d dans de deep des deux dix door driver
droit droite droites du echappement eclats elle en end entiere entierement environ essieu est et face fender ferme feu feux
flanc fort forte fortement front frontal gauche gauches grand grande grille gros grosse hayon headlight hood huge il important
in is jante joint jupe jusqu l la large lateral laterale le left les liston longue longueur lunette malle meme milieu miroir
moitie montant ne net nette niveau nombreuses of off on optique optiques ouvert par pare partie passager peinture phare phares
place plastique plastiques plus poignee porte portes portiere portieres presente pris profond profonde profondes profondeur
protection qui radiateur rear reste retroviseur roof roue rouge route s sa seuil side sillon sont sous spoiler suite sur tailgate
apparent long panneau trace traces view visible visibles the toit tole toute tres trois trunk un une vehicule vers vitrage vitre vitres voiture vu wheel wing zone""".split())


def understood(text):
    """Vrai si tous les mots de la légende sont connus ou décrivent un dommage."""
    rest = re.sub(rf"\b\w*{HURT}\w*", " ", re.sub(r"pare-?(?:chocs?|brises?|boue)", " ", reading.plain(text)))
    return all(w in KNOWN for w in re.findall(r"[a-z]+", rest))


CLASSES = {"rayure": "minor", "bosse": "moderate", "phare cassé": "moderate",
           "vitre cassée": "moderate", "déchirure": "severe", "perforation": "severe",
           "pièce manquante": "severe"}
FR = {"minor": "léger", "moderate": "moyen", "severe": "important"}


def damaged(text):
    """True, False, ou None quand la description ne permet pas de conclure."""
    t = re.sub(r"pare-?(?:chocs?|brises?|boue)", "", reading.plain(text))
    clear, hurt = re.search(CLEAR, t), re.search(HURT, re.sub(CLEAR, " ", t))
    if clear:
        return None if hurt else False  # « intact mais rayé » : on ne tranche pas
    if hurt and re.search(DENY, t):
        return None                     # une négation traîne dans la phrase : un humain regarde
    return True if hurt and understood(text) else None


def severity_of(text):
    t = re.sub(r"pare-?(?:chocs?|brises?|boue)", "", reading.plain(text))
    return ("severe" if re.search(SEVERE, t) else
            "minor" if re.search(MINOR, t) and not re.search(MEDIUM, t) else "moderate")


def photo(path, n):
    """Vraie photo. « Rien détecté » ne prouve pas l'absence de dommage : confiance moyenne."""
    if not vision.ready():
        raise ExtractionFailed("Modèle de vision non installé : photo non analysée")
    found = vision.detect(path)
    best = found[0] if found else None
    cal = vision.calibration()
    if best is None:
        kind, severity, conf, text = ("not-detected", "uncertain", 0.5,
                                      "Le modèle ne repère rien, ce qui ne prouve pas l'absence de dommage")
    elif cal["validated"] and best["conf"] >= cal["sure"]:
        kind, conf = "damage", best["conf"]
        severity = CLASSES.get(best["name"], "moderate")
        text = f"Dommage détecté : {best['name']}, plutôt {FR[severity]}"
        if conf < cal.get("auto", cal["sure"]):      # assez sûr pour le montrer, pas pour payer
            kind, severity = "probable", "uncertain"
            text = f"Dommage probable : {best['name']}, à confirmer par un gestionnaire"
    else:
        kind, severity, conf = "doubt", "uncertain", best["conf"]
        text = f"Dommage possible, à confirmer : {best['name']}"
    taken = vision.taken(path)
    return Evidence(evidence_id=f"ev-image-photo-{n}-{kind}", source_type="image",
                    source_ref=path.name, claim=text + ".", confidence=conf,
                    attributes={"zone": "zone non précisée", "severity": severity,
                                "found": found[:5], "detection_state": kind,
                                "threshold_validated": cal["validated"],
                                **({"taken_date": taken} if taken else {})},
                    trace={"method": "Détection YOLO, modèle entraîné sur VehiDE",
                           "document": path.name, "sha256": sha256_file(path),
                           "model_version": "vision.pt " + sha256_file(vision.MODEL)[:12]
                           if vision.MODEL.exists() else None,
                           "zone": best["box"] if best else None})


def drawing(path):
    """Dessin SVG du kit."""
    m = re.search(r"<desc[^>]*>(.*?)</desc>", path.read_text(encoding="utf-8", errors="replace"), re.S)
    hit = damaged(m.group(1)) if m else None
    if hit is None:
        raise LowQuality(f"Image non exploitable : {path.name}")
    slug = re.sub(r"[^a-z0-9]+", "-", reading.plain(path.stem)).strip("-") or "image"
    yes, no, zone = VIEWS.get(path.stem) or (
        f"ev-image-{slug}-damage", f"ev-image-{slug}-clear",
        " ".join(reading.zones(m.group(1))) or "zone non précisée")
    return Evidence(
        evidence_id=yes if hit else no, source_type="image",
        source_ref=f"{path.name}#desc", confidence=0.9 if hit else 0.86,
        claim=("Dommage visible" if hit else "Aucun dommage notable") + f" : {zone}.",
        attributes={"zone": zone, "parts": reading.parts(m.group(1)),
                    "severity": severity_of(m.group(1)) if hit else "none"},
        trace={"method": "Lecture de la description du dessin SVG (pas de vision)",
               "document": path.name, "sha256": sha256_file(path),
               "excerpt": m.group(1).strip()})


def run(claim):
    """Lit TOUTES les photos : une photo ratée ne fait pas perdre les autres."""
    out, error = [], None
    for path in files_of(claim, IMAGES):
        try:
            if not path.exists() or path.stat().st_size == 0:
                raise LowQuality(f"Image vide ou introuvable : {path.name}")
            out.append(drawing(path) if path.suffix.lower() == ".svg" else photo(path, len(out) + 1))
        except AgentError as e:
            error = error or e
    if error and not out:
        raise error
    return out
