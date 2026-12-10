"""Transcription avec Whisper, sur votre PC. Premier lancement : téléchargement du modèle."""
import importlib.util
import math
from functools import lru_cache
from threading import Lock
from . import config
from .errors import ExtractionFailed, LowQuality

MAX_SECONDS = 300
lock = Lock()


def ready():
    return importlib.util.find_spec("faster_whisper") is not None


@lru_cache(maxsize=1)
def load():
    from faster_whisper import WhisperModel
    return WhisperModel(config.get("WHISPER_MODEL", "small"), device="cpu", compute_type="int8")


@lru_cache(maxsize=64)
def _transcribe(path, _date):
    with lock:
        try:
            model = load()
        except Exception as e:
            raise ExtractionFailed("Modèle audio non téléchargé : vérifiez Internet") from e
        try:
            segments, info = model.transcribe(path, language="fr", vad_filter=True)
            if info.duration > MAX_SECONDS:
                raise LowQuality("Audio trop long (5 minutes maximum)")
            parts = list(segments)
        except LowQuality:
            raise
        except Exception as e:
            raise LowQuality("Audio illisible") from e
    text = " ".join(p.text.strip() for p in parts).strip()
    if not text:
        raise LowQuality("Audio inaudible")
    sure = math.exp(sum(p.avg_logprob for p in parts) / len(parts))
    return text, round(min(max(sure, 0), 1), 2)


def transcribe(path):
    return _transcribe(str(path), path.stat().st_mtime_ns)
