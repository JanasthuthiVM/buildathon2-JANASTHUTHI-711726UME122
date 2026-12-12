"""SQLite storage. Amounts are stored as whole paise to avoid rounding drift."""
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).with_name("expenses.db")
COLUMNS = ["id", "date", "amount", "type", "category", "description"]


def _run(sql, params=()):
    with closing(sqlite3.connect(DB_PATH)) as con, con:
        return con.execute(sql, params).fetchall()


def init_db():
    _run("""CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL,
        paise INTEGER NOT NULL CHECK (paise > 0),
        type TEXT NOT NULL CHECK (type IN ('Income', 'Expense')),
        category TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '')""")


def _values(day, amount, kind, category, description):
    return (day.isoformat(), round(amount * 100), kind, category, description.strip())


def add(day, amount, kind, category, description):
    _run("INSERT INTO transactions (date, paise, type, category, description) VALUES (?,?,?,?,?)",
         _values(day, amount, kind, category, description))


def update(row_id, day, amount, kind, category, description):
    _run("UPDATE transactions SET date=?, paise=?, type=?, category=?, description=? WHERE id=?",
         (*_values(day, amount, kind, category, description), row_id))


def delete(row_id):
    _run("DELETE FROM transactions WHERE id=?", (row_id,))


def load():
    rows = _run("SELECT id, date, paise / 100.0, type, category, description "
                "FROM transactions ORDER BY date DESC, id DESC")
    df = pd.DataFrame(rows, columns=COLUMNS)
    df["date"] = pd.to_datetime(df["date"])
    return df
