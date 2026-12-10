"""Contrôle de qualité d'une photo avant l'analyse. Seuils larges, choisis à la main."""
from PIL import ImageFilter, ImageStat

DARK, BRIGHT, FLAT, SOFT = 18, 244, 6, 4


def problem(image):
    """Raison de refus, ou None."""
    g = image.convert("L")
    g.thumbnail((512, 512))
    s = ImageStat.Stat(g)
    if s.mean[0] < DARK:
        return "Photo trop sombre"
    if s.mean[0] > BRIGHT:
        return "Photo trop claire"
    if s.stddev[0] < FLAT:
        return "Photo sans contenu visible"
    edges = g.filter(ImageFilter.Kernel((3, 3), (0, 1, 0, 1, -4, 1, 0, 1, 0), 1, 128))
    if ImageStat.Stat(edges.crop((2, 2, g.width - 2, g.height - 2))).var[0] < SOFT:
        return "Photo floue"
    return None
