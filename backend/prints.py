"""Pièces déjà vues : empreinte exacte (SHA-256) et, pour les photos, empreinte visuelle (dHash).

Le dHash résiste à un changement de taille ou de compression. Il ne résiste ni à un fort recadrage
ni à un miroir. Une ressemblance est un signal à vérifier, jamais une preuve."""
from functools import lru_cache
from pathlib import Path
from PIL import Image
from .evidence import sha256_file
from .ingest import DOCS, IMAGES, ROOT, SAMPLE

NEAR = 6                        # bits différents, au plus, sur 64


@lru_cache(maxsize=512)
def _visual(path, _date):
    try:
        with Image.open(path) as im:
            px = list(im.convert("L").resize((9, 8)).tobytes())
    except Exception:
        return None             # SVG ou image illisible : pas d'empreinte visuelle
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = bits << 1 | (px[row * 9 + col] > px[row * 9 + col + 1])
    # Une image unie ressemble à toutes les autres : on l'ignore.
    return bits if 12 <= bits.bit_count() <= 52 else None


def visual(path):
    return _visual(str(path), Path(path).stat().st_mtime_ns)


def known():
    """Fichiers de démonstration, que tout le monde dépose : ils ne comptent pas."""
    files = [f for d in (SAMPLE, ROOT / "demo", ROOT / "demo_photos") if d.exists() for f in d.rglob("*") if f.is_file()]
    return {sha256_file(f) for f in files}


def seen_before(new, old):
    pick = lambda files: [Path(f) for f in files  # noqa: E731
                          if Path(f).suffix.lower() in IMAGES | DOCS and Path(f).exists()]
    skip = known()
    new = [f for f in pick(new) if sha256_file(f) not in skip]
    old = pick(old)
    exact = {sha256_file(f) for f in old}
    if any(sha256_file(f) in exact for f in new):
        return True
    looks = [v for f in old if f.suffix.lower() in IMAGES and (v := visual(f)) is not None]
    return any((a ^ b).bit_count() <= NEAR for f in new if f.suffix.lower() in IMAGES
               and (a := visual(f)) is not None for b in looks)
