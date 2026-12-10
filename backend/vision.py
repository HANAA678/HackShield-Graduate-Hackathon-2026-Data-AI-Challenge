"""Analyse de vraies photos avec le modèle entraîné sur VehiDE (models/vision.pt)."""
import json
from datetime import date
from functools import lru_cache
from threading import Lock
from PIL import Image
from . import media
from .config import ROOT
from .errors import LowQuality

MODEL = ROOT / "models/vision.pt"
# Seuils réglés sur la validation VehiDE si models/vision_calibration.json existe (notebook Colab).
CALIBRATION = ROOT / "models/vision_calibration.json"
DOUBT = 0.25
DEFAULT_SURE = 0.50
# Payer sans humain demande plus de certitude que montrer un dommage : à 0,70, la courbe de
# validation (results/vision/seuil.png) descend vers 2 % de fausses alertes, contre 7 % à 0,55.
AUTO = 0.70


def calibration(path=None):
    """Ne jamais présenter un seuil invalide comme calibré."""
    try:
        data = json.loads((path or CALIBRATION).read_text("utf-8"))
        value = data.get("sure")
        measured = isinstance(data.get("test_fausses_alertes_pct"), (int, float))   # ancien format du notebook
        if (data.get("calibration_valid", measured) is True and type(value) in (float, int)
                and DOUBT <= value <= 1):
            pay = data.get("auto")                  # mesuré sur des voitures intactes, si on l'a fait
            pay = float(pay) if type(pay) in (float, int) and DOUBT <= pay <= 1.01 else AUTO
            return {"sure": float(value), "auto": max(pay, float(value)), "validated": True,
                    "scope": "zones sans dommage annoté ; pas véhicules intacts"}
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return {"sure": DEFAULT_SURE, "auto": AUTO, "validated": False, "scope": "seuil provisoire"}


SURE = calibration()["sure"]
MIN_SIDE = 200                  # en pixels
lock = Lock()                   # une seule photo à la fois


@lru_cache(maxsize=1)
def load(_):
    from ultralytics import YOLO
    return YOLO(MODEL)


def ready():
    if not MODEL.exists():
        return False
    try:
        import ultralytics  # noqa: F401
    except ImportError:
        return False
    return True


@lru_cache(maxsize=256)
def _detect(path, _file_date, model_date):
    try:
        with Image.open(path) as im:
            im.load()
            image = im.convert("RGB")
    except Exception as e:
        raise LowQuality("Photo illisible") from e
    w, h = image.size
    if min(w, h) < MIN_SIDE:
        raise LowQuality("Photo trop petite")
    bad = media.problem(image)
    if bad:
        raise LowQuality(bad)
    with lock:
        r = load(model_date)(image, conf=DOUBT, verbose=False)[0]
    found = [{"name": r.names[int(b.cls)], "conf": float(b.conf),
              "box": [round(float(x), 4) for x in b.xyxyn[0]]} for b in r.boxes]
    return sorted(found, key=lambda x: -x["conf"])


def taken(path):
    """Date de prise de vue écrite par l'appareil (EXIF), ou None. Elle peut être fausse ou absente."""
    try:
        with Image.open(path) as im:
            text = im.getexif().get_ifd(0x8769).get(0x9003) or ""
        day = str(text)[:10].replace(":", "-")
        return date.fromisoformat(day).isoformat()
    except (OSError, ValueError, SyntaxError):
        return None


def detect(path):
    """Dommages trouvés, du plus sûr au moins sûr. Résultat gardé en mémoire."""
    return _detect(str(path), path.stat().st_mtime_ns, MODEL.stat().st_mtime_ns)
