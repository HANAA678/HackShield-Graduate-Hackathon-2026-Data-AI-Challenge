"""Prépare et envoie le rendu : python -m tools.rendre

1. demande le nom de l'équipe et les membres   2. écrit le rapport PDF
3. copie le projet dans votre fork, sur la branche BRANCH_<équipe>   4. envoie, après votre accord.
Rien ne part sur GitHub avant que vous ayez répondu « oui ». Ne touche jamais au dépôt central."""
import fnmatch
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "HackShield-Graduate-Hackathon-2026-Data-AI-Challenge"
NEVER = (".env", ".env.*", "comptes*", "*.db", "*.db-*", "*.pyc", "*.log", "journal.jsonl", "rejected.jsonl", "*.zip")
FOLDERS = {"uploads", "demo_photos", "demo_audio", "photos_intactes", "audio-test", ".venv", ".git", "__pycache__", ".pytest_cache"}


def branch(team):
    return "BRANCH_" + re.sub(r"[\s~^:?*\[\\]+", "-", team.strip()).strip("-.")


def allowed(path):
    path = Path(path)
    if path.name == ".env.example":
        return True
    return not (FOLDERS & set(path.parts) or any(fnmatch.fnmatch(path.name, x) for x in NEVER))


def ask(text, default=""):
    while True:
        value = input(text + (f" [{default}]" if default else "") + " : ").strip() or default
        if value:
            return value


def git(*args, cwd=None, check=True):
    r = subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, encoding="utf-8", errors="replace")
    if check and r.returncode:
        raise SystemExit("Git a échoué (" + args[0] + ") :\n" + (r.stderr or r.stdout))
    return r


def identity():
    f = ROOT / "rapport/equipe.json"
    old = json.loads(f.read_text("utf-8"))
    clean = lambda v: "" if "COMPLETER" in v else v  # noqa: E731
    team = ask("Nom exact de l'équipe", clean(old["equipe"]))
    known, members = old["membres"], []
    n = int(ask("Nombre de membres", str(max(2, len(known)))))
    for i in range(n):
        m = known[i] if i < len(known) else {"nom": "", "email": "", "role": ""}
        print(f"Membre {i + 1}")
        members.append({"nom": ask("  Prénom et nom", clean(m["nom"])), "email": ask("  E-mail", clean(m["email"])),
                        "role": ask("  Rôle dans le projet", clean(m["role"]) or "Développement et évaluation")})
    f.write_text(json.dumps({"equipe": team, "branche": branch(team), "membres": members}, indent=2, ensure_ascii=False), "utf-8")
    return team


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if not shutil.which("git"):
        raise SystemExit("Git n'est pas installé : https://git-scm.com/downloads")
    team = identity()
    name = branch(team)
    subprocess.run([sys.executable, "-m", "tools.build_report"], cwd=ROOT, check=True)
    if "--rapport" in sys.argv:
        return print("Rapport prêt : rapport/Rapport_VeriClaim.pdf")
    user = ask("Votre pseudo GitHub")
    url, target = f"https://github.com/{user}/{REPO}.git", ROOT.parent / "rendu-github"
    if git("ls-remote", url, check=False).returncode:
        raise SystemExit(f"Fork introuvable : {url}\nCréez-le d'abord avec le bouton Fork du dépôt officiel.")
    if target.exists():
        raise SystemExit(f"Le dossier {target} existe déjà. Renommez-le ou supprimez-le, puis relancez.")
    print("Copie de votre fork...")
    git("clone", "-q", url, str(target))
    exists = git("ls-remote", "--heads", "origin", name, cwd=target).stdout.strip()
    git("checkout", "-q", *(["-B", name, "origin/" + name] if exists else ["-b", name]), cwd=target)
    count = 0
    for f in sorted(ROOT.rglob("*")):
        rel = f.relative_to(ROOT)
        if f.is_file() and allowed(rel):
            (target / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, target / rel)
            count += 1
    git("config", "core.autocrlf", "false", cwd=target)
    git("config", "core.longpaths", "true", cwd=target)
    if not git("config", "user.email", cwd=target, check=False).stdout.strip():
        git("config", "user.name", user, cwd=target)
        git("config", "user.email", f"{user}@users.noreply.github.com", cwd=target)
    git("add", "-A", cwd=target)
    bad = [x for x in git("ls-files", "-z", cwd=target).stdout.split("\0") if x and not allowed(x)]
    if bad:
        raise SystemExit("Arrêt, fichiers privés détectés : " + ", ".join(bad[:5]))
    if git("status", "--porcelain", cwd=target).stdout.strip():
        git("commit", "-q", "-m", "VeriClaim : rendu du hackathon", cwd=target)
    print(f"\n{count} fichiers prêts. Équipe : {team}. Branche : {name}. Destination : {url}")
    print("Attention : le rapport contient vos e-mails et sera visible si le fork est public.")
    if input("Envoyer sur GitHub maintenant ? (oui/non) : ").strip().lower() not in ("oui", "o"):
        return print(f"Rien n'est envoyé. Pour envoyer plus tard : cd \"{target}\" puis git push -u origin {name}")
    print("Envoi... GitHub peut ouvrir une fenêtre de connexion.")
    subprocess.run(["git", "push", "-u", "origin", name], cwd=target, check=True)
    print(f"\nC'est envoyé. Vérifiez ici : https://github.com/{user}/{REPO}/tree/{name}")


if __name__ == "__main__":
    main()
