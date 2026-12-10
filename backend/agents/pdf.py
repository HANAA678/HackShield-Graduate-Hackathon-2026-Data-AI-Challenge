"""Agent documents : extrait montant, date et zone du devis (.txt ou .pdf)."""
import re
import math
from pypdf import PdfReader
from .. import ocr, reading
from ..errors import AgentError, ExtractionFailed, LowQuality
from ..evidence import sha256_file
from ..ingest import DOCS, files_of
from ..models import Evidence


def read_pages(path):
    if path.suffix.lower() == ".txt":
        return [path.read_text(encoding="utf-8", errors="replace")]
    try:
        return [p.extract_text() or "" for p in PdfReader(path).pages]
    except Exception as e:
        raise LowQuality(f"PDF illisible : {path.name}") from e


def parse_amount(text):
    """« 1 850,50 », « 1.850 » ou « 1850.50 » -> nombre."""
    t = re.sub(r"\s", "", text).strip(".,")
    last = max(t.rfind(","), t.rfind("."))
    if last >= 0:
        other = "." if t[last] == "," else ","
        decimal = other in t or len(t) - last - 1 in (1, 2)
        if decimal and t.count(t[last]) == 1:
            return float(re.sub(r"[.,]", "", t[:last]) + "." + t[last + 1:])
    return float(re.sub(r"[.,]", "", t))


# Libellés du total, du plus sûr au moins sûr. « HT » est exclu : ce n'est pas le montant à payer.
NUMBER = r"\s*(?:\(?(?:ttc|toutes taxes(?: comprises)?)\)?)?\s*(?:en euros)?\s*[:=]?\s*(?:EUR|€)?\s*(\d[\d \t\u00a0\u202f.,]*)"
LABELS = [r"montant\s+total\s+ttc", r"total\s+(?:a|à)\s+payer", r"total\s+(?:g[ée]n[ée]ral\s+)?ttc",
          r"montant\s+ttc", r"net\s+(?:a|à)\s+payer",
          r"(?:montant\s+)?(?:a|à)\s+r[ée]gler", r"(?:co[uû]t|prix)\s+total(?:\s+des\s+r[ée]parations)?",
          r"total\s+(?:des\s+r[ée]parations|toutes\s+taxes\s+comprises)"]
DATE = r"(?:date\s+(?:du\s+devis|d'[ée]mission)|devis\s+(?:[ée]tabli|[ée]mis)\s+le|(?:fait|dat[ée]|[ée]tablie?|[ée]mise?)\s+(?:le|du)|(?:expertise|estimation|devis|facture)[^\n:]{0,20}\s+du|^\s*date|^\s*[a-z\u00c0-\u017f -]{2,25},\s*le)\s*:?\s*([^\n]{6,30})"


CANCELLED = re.compile(r"\bannul[ée]e?\b|^\s*(?:facture\s+d.)?avoir\b|\bcancell?ed\b|\bcredit note\b", re.I | re.M)
FOREIGN = re.compile(r"\b(?:mad|dhs?|dirhams?|usd|dollars?|gbp|chf|cad|tnd|dzd|xof|fcfa)\b|[$£]", re.I)


def pages_of(doc):
    """(pages, scanné ?)"""
    pages, scanned = read_pages(doc), False
    if not "".join(pages).strip() and doc.suffix.lower() == ".pdf" and ocr.ready():
        pages, scanned = ocr.read_pages(doc), True      # PDF scanné
    if not "".join(pages).strip():
        raise LowQuality(f"Aucun texte lisible : {doc.name} (OCR nécessaire)")
    return [re.sub(r"t\.\s?t\.\s?c\.?", "TTC", p, flags=re.I) for p in pages], scanned


# Une date qui ne parle pas du devis lui-même.
OTHER_DAY = re.compile(r"accident|sinistre|valable|valid|ech[ée]ance|[ée]ch[ée]ance|rendez|naissance|jusqu", re.I)


def only_date(text):
    """Dernier recours : la seule date du document, si aucune autre ne peut prêter à confusion."""
    lines = [(x, reading.a_date(x)) for x in text.splitlines()]
    found = {d for x, d in lines if d}
    return found.pop() if len(found) == 1 and not any(OTHER_DAY.search(x) for x, d in lines if d) else None


def statement(doc, pages, scanned):
    """Constat amiable : date et circonstances. None si ce document n'en est pas un."""
    whole = "\n".join(pages)
    if not re.search(r"\bconstat\b", whole, re.I):
        return None
    day = re.search(r"date\s+(?:de\s+l['’ ]?accident|du\s+sinistre)\s*:?\s*([^\n]{6,30})", whole, re.I)
    told = re.search(r"circonstances?\s*:?\s*([^\n]+)", whole, re.I)
    attrs = {"incident_date": reading.a_date(day.group(1)) if day else None,
             "incident_type": reading.incident_kind(told.group(1)) if told else None,
             "zones": reading.zones(told.group(1)) if told else []}
    if not any(attrs.values()):
        return None
    when = attrs["incident_date"]
    return Evidence(evidence_id="ev-pdf-statement", source_type="pdf",
                    source_ref=f"{doc.name}#Constat", confidence=0.7 if scanned else 0.85,
                    claim="Constat amiable" + (f" du {when}." if when else "."), attributes=attrs,
                    trace={"method": "Règles de lecture du constat" + (", après OCR" if scanned else ""),
                           "document": doc.name, "sha256": sha256_file(doc),
                           "excerpt": " / ".join(x.group(0).strip()[:150] for x in (day, told) if x)})


# Dernier recours : une ligne qui parle d'un total, sans HT, TVA, acompte... et un seul montant.
OTHER = re.compile(r"^(?=.*\b(?:ttc|total|somme|prix|co[uû]t|montant|facture|r[ée]gler|due?)\b)"
                   r"(?!.*\b(?:ht|tva|sous|acompte|remise|hors|franchise|ignore\w*|paie\w*)\b)"
                   r"[^\d\n]{3,60}?[:=]?\s*(\d[\d \t\u00a0\u202f.,]*)(?:EUR|€|euros?)", re.I | re.M)


def generic(pages):
    found = [(m, n) for n, text in enumerate(pages, 1) for m in OTHER.finditer(text)]
    return found if len({parse_amount(m.group(1)) for m, _ in found}) == 1 else []


def voted(doc, value):
    """Vrai si au moins une autre lecture OCR, à une autre taille, trouve le même montant."""
    for scale in ocr.SCALES[1:]:
        text = "\n".join(ocr.read_pages(doc, scale))
        for label in LABELS:
            for m in re.finditer(r"(?<!sous-)(?<!sous )\b" + label + NUMBER, text, re.I):
                if abs(parse_amount(m.group(1)) - value) < 0.01:
                    return True
        if any(abs(parse_amount(m.group(1)) - value) < 0.01 for m, _ in generic([text])):
            return True
    return False


def extract(doc, pages, scanned):
    """Preuve tirée d'un devis, ou une erreur explicite."""
    hits = [(m, n) for label in LABELS for n, text in enumerate(pages, 1)
            for m in re.finditer(r"(?<!sous-)(?<!sous )\b" + label + NUMBER, text, re.I)]
    if not hits:
        hits = generic(pages)
    if not hits:
        raise ExtractionFailed(f"Montant introuvable dans {doc.name}")
    values = {parse_amount(m.group(1)) for m, _ in hits}
    if len(values) > 1:
        raise ExtractionFailed(f"Montant ambigu dans {doc.name} : plusieurs totaux différents")
    (m, page), value = hits[0], values.pop()
    if not math.isfinite(value) or value < 0:
        raise ExtractionFailed(f"Montant invalide dans {doc.name}")
    if re.search(r"-\d", m.group(0)[: m.start(1) - m.start(0) + 1]):
        raise ExtractionFailed(f"Montant invalide dans {doc.name} : il est négatif")
    if CANCELLED.search("\n".join(pages)):
        raise ExtractionFailed(f"Montant incertain dans {doc.name} : document annulé ou avoir")
    if FOREIGN.search(m.group(0) + m.string[m.end():m.end() + 12].split("\n")[0]):
        raise ExtractionFailed(f"Montant incertain dans {doc.name} : devise autre que l'euro")
    if scanned and not voted(doc, value):
        raise ExtractionFailed(f"Montant incertain dans {doc.name} : les lectures OCR diffèrent")
    whole = "\n".join(pages)
    date = next((x for x in re.finditer(DATE, whole, re.I | re.M)
                 if reading.a_date(x.group(1))), None)
    zone = re.search(r"\bzones?\b[^:\n]{0,25}:\s*([^\n]+)", whole, re.I)
    attrs = {"amount_eur": value}
    if date:
        attrs["estimate_date"] = reading.a_date(date.group(1))
    elif only_date(whole):
        attrs["estimate_date"] = only_date(whole)
    if zone and reading.zones(zone.group(1), field=True):
        attrs["zones"] = reading.zones(zone.group(1), field=True)
    if scanned:
        attrs["ocr"] = True
    is_pdf = doc.suffix.lower() == ".pdf"
    excerpt = " / ".join(x.group(0).strip() for x in (m, date, zone) if x)
    when = attrs.get("estimate_date")
    return Evidence(evidence_id="ev-pdf-estimate-amount", source_type="pdf",
                    source_ref=f"{doc.name}#Montant total TTC", confidence=0.8 if scanned else 0.99,
                    claim=f"Le devis indique {value:g} EUR TTC"
                          + (f", daté du {when}." if when else "."),
                    attributes=attrs,
                    trace={"method": ("OCR (RapidOCR)" if scanned else "pypdf" if is_pdf else "Lecture du texte")
                           + " et expression régulière", "document": doc.name,
                           "sha256": sha256_file(doc), "page": page if is_pdf else None,
                           "excerpt": excerpt})


def run(claim):
    """Lit TOUS les documents. Le premier devis fait foi ; un autre montant devient une preuve à part."""
    error, quotes, other = None, [], []
    for doc in files_of(claim, DOCS):
        try:
            if not doc.exists():
                raise LowQuality(f"Document introuvable : {doc.name}")
            pages, scanned = pages_of(doc)
            found = statement(doc, pages, scanned)
            try:
                quotes.append(extract(doc, pages, scanned))
            except AgentError:
                if not found:
                    raise
            if found and not other:
                other.append(found)
        except AgentError as e:
            error = error or e
    if error and not quotes:
        raise error
    if error:
        quotes[0].attributes["other_unread"] = True     # un autre document reste illisible
    for e in quotes[1:]:
        if abs(e.attributes["amount_eur"] - quotes[0].attributes["amount_eur"]) > 0.01:
            e.evidence_id = "ev-pdf-estimate-other"
            return [quotes[0], e, *other]
    return quotes[:1] + other           # liste vide : absence signalée par la validation
