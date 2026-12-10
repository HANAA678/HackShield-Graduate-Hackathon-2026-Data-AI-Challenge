"""Isolation de l'arbitre : pendant sa décision, toute ouverture de fichier ou connexion réseau
est bloquée par Python lui-même (sys.addaudithook).

C'est un garde-fou contre l'erreur, pas une prison contre un programme malveillant."""
import sys
from contextlib import contextmanager
from contextvars import ContextVar
from .errors import BlindViolation

_blind = ContextVar("blind", default=False)
FORBIDDEN = {"os.listdir", "os.scandir", "os.walk", "glob.glob", "socket.connect",
             "socket.getaddrinfo", "subprocess.Popen", "os.system", "sqlite3.connect"}


def _hook(event, args):
    if event not in FORBIDDEN and event != "open":
        return
    if not _blind.get():
        return
    if event == "open":
        name = str(args[0]) if args else ""
        if isinstance(args[0], int) or name.endswith((".py", ".pyc")):
            return                          # chargement de code Python, pas une pièce
    _blind.set(False)                       # évite une boucle pendant l'affichage de l'erreur
    raise BlindViolation(f"L'arbitre a tenté un accès interdit ({event}).")


sys.addaudithook(_hook)


@contextmanager
def blind():
    token = _blind.set(True)
    try:
        yield
    finally:
        _blind.reset(token)
