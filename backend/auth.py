"""Connexion des clients et des gestionnaires. Les droits sont contrôlés ici, côté serveur.

Au premier lancement, des comptes de démonstration sont créés avec des mots de passe aléatoires.
Ils sont affichés dans le terminal et notés dans comptes-demo.txt. Ce fichier et comptes.json ne
vont jamais sur Git. Pour désactiver la connexion : VERICLAIM_AUTH=0 dans le fichier .env."""
import hashlib
import hmac
import json
import re
import secrets
import time
from . import config

ACCOUNTS = config.ROOT / "comptes.json"
NOTE = config.ROOT / "comptes-demo.txt"
COOKIE, HOURS, MAX_FAILS, WAIT = "vericlaim_session", 8, 5, 60
DEMO = {"client1": "client", "client2": "client", "gestionnaire": "agent"}
SESSIONS, FAILS = {}, {}

API = re.compile(r"^/(claims|reviews|rejected|metrics|bench|evidence-lab|evidence-store|ai)(/|$)")
ONE = re.compile(r"^/claims/([^/]+)(?:/(letter|documents|contest|files/\d+))?/?$")
WRITE = {"documents", "contest"}


def enabled():
    return config.get("VERICLAIM_AUTH", "1") != "0"


def digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


def accounts():
    if not ACCOUNTS.exists():
        out, lines = {}, []
        for name, role in DEMO.items():
            password, salt = secrets.token_hex(4), secrets.token_hex(16)
            out[name] = {"role": role, "salt": salt, "hash": digest(password, salt)}
            lines.append(f"{name} : {password}")
        ACCOUNTS.write_text(json.dumps(out, indent=2), encoding="utf-8")
        NOTE.write_text("Comptes de démonstration VeriClaim (ne pas publier)\n\n"
                        + "\n".join(lines) + "\n", encoding="utf-8")
        print("\nComptes de démonstration VeriClaim :\n  " + "\n  ".join(lines) + "\n", flush=True)
    return json.loads(ACCOUNTS.read_text(encoding="utf-8"))


def login(name, password):
    """Jeton de session, ou None. Lève PermissionError après trop d'échecs."""
    fails = [t for t in FAILS.get(name, []) if time.time() - t < WAIT]
    if len(fails) >= MAX_FAILS:
        raise PermissionError
    user = accounts().get(name)
    # Même calcul pour un compte inconnu : le temps de réponse n'apprend rien.
    found = digest(password, user["salt"] if user else "00" * 16)
    if not user or not hmac.compare_digest(found, user["hash"]):
        FAILS[name] = [*fails, time.time()]
        return None
    FAILS.pop(name, None)
    token = secrets.token_urlsafe(32)
    SESSIONS[token] = {"name": name, "role": user["role"], "until": time.time() + HOURS * 3600}
    return token


def who(token):
    s = SESSIONS.get(token or "")
    if s and s["until"] < time.time():
        SESSIONS.pop(token, None)
        return None
    return s


def refusal(method, path, user, owner_of):
    """None si la requête est permise, sinon le code HTTP à renvoyer. Interdit par défaut."""
    if not API.match(path):
        return None                     # page, styles, connexion
    if not user:
        return 401
    if user["role"] == "agent":
        return None
    if path.rstrip("/") == "/claims":
        return None if method in ("GET", "POST") else 403
    m = ONE.match(path)
    if not m:
        return 403
    if owner_of(m.group(1)) != user["name"]:
        return 404                      # on ne dit pas qu'un dossier existe
    return None if method == ("POST" if m.group(2) in WRITE else "GET") else 403


def policy_allowed(name, policy_id):
    """Attribution fictive locale ; à remplacer par le référentiel de l'assureur."""
    allowed = {"client1": {"POL-SYN-AUTO-001", "POL-SYN-AUTO-002"},
               "client2": {"POL-SYN-AUTO-003", "POL-SYN-AUTO-004"}}
    return not any(policy_id in ids for owner, ids in allowed.items() if owner != name)
