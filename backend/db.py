"""Sauvegarde des dossiers dans un fichier SQLite : rien ne se perd au redémarrage."""
import sqlite3
from contextlib import closing
from .ingest import ROOT
from .models import Case

PATH = ROOT / "vericlaim.db"


def connect():
    con = sqlite3.connect(PATH)
    con.execute("CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, data TEXT NOT NULL)")
    return con


def save(case):
    with closing(connect()) as con, con:
        con.execute("INSERT INTO cases VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET data = excluded.data",
                    (case.claim["claim_id"], case.model_dump_json()))


def load_all():
    with closing(connect()) as con:
        rows = con.execute("SELECT data FROM cases ORDER BY rowid").fetchall()
    return [Case.model_validate_json(r[0]) for r in rows]
