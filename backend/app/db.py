import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  username TEXT NOT NULL,
  username_key TEXT NOT NULL UNIQUE,
  nickname TEXT NOT NULL DEFAULT '',
  password_hash TEXT NOT NULL,
  password_salt TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
  token_hash TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS families (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  name TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS cats (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  family_id TEXT NOT NULL DEFAULT '',
  name TEXT NOT NULL,
  photo TEXT NOT NULL DEFAULT '',
  breed TEXT NOT NULL DEFAULT '',
  birthday TEXT NOT NULL DEFAULT '',
  gender TEXT NOT NULL DEFAULT '',
  weight REAL,
  personality TEXT NOT NULL DEFAULT '',
  notes TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS weight_records (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  cat_id TEXT NOT NULL,
  recorded_on TEXT NOT NULL,
  value_kg REAL NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS vaccines (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  cat_id TEXT NOT NULL,
  item TEXT NOT NULL,
  given_on TEXT NOT NULL,
  next_on TEXT,
  interval_unit TEXT,
  interval_count INTEGER,
  anchor_day INTEGER,
  lead_days INTEGER NOT NULL DEFAULT 0,
  notes TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dewormings (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  cat_id TEXT NOT NULL,
  item TEXT NOT NULL,
  given_on TEXT NOT NULL,
  next_on TEXT,
  interval_unit TEXT,
  interval_count INTEGER,
  anchor_day INTEGER,
  lead_days INTEGER NOT NULL DEFAULT 0,
  notes TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS visits (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  cat_id TEXT NOT NULL,
  visited_on TEXT NOT NULL,
  symptoms TEXT NOT NULL DEFAULT '',
  diagnosis TEXT NOT NULL DEFAULT '',
  medication TEXT NOT NULL DEFAULT '',
  follow_up_on TEXT,
  interval_unit TEXT,
  interval_count INTEGER,
  anchor_day INTEGER,
  lead_days INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS diets (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  cat_id TEXT NOT NULL,
  recorded_on TEXT NOT NULL,
  food TEXT NOT NULL,
  amount REAL NOT NULL,
  unit TEXT NOT NULL,
  notes TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS completions (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  cat_id TEXT NOT NULL,
  source_kind TEXT NOT NULL,
  source_id TEXT NOT NULL,
  completed_on TEXT NOT NULL,
  previous_next_on TEXT,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_families_owner ON families(owner_id);
CREATE INDEX IF NOT EXISTS idx_cats_owner ON cats(owner_id);
CREATE INDEX IF NOT EXISTS idx_weights_owner_cat ON weight_records(owner_id, cat_id);
CREATE INDEX IF NOT EXISTS idx_vaccines_owner_cat ON vaccines(owner_id, cat_id);
CREATE INDEX IF NOT EXISTS idx_dewormings_owner_cat ON dewormings(owner_id, cat_id);
CREATE INDEX IF NOT EXISTS idx_visits_owner_cat ON visits(owner_id, cat_id);
CREATE INDEX IF NOT EXISTS idx_diets_owner_cat ON diets(owner_id, cat_id);
CREATE INDEX IF NOT EXISTS idx_completions_source ON completions(owner_id, source_kind, source_id);
"""


def db_path() -> Path:
    raw = os.environ.get("MIAOJIA_DB_PATH")
    if raw:
        path = Path(raw)
    else:
        path = Path(__file__).resolve().parents[1] / "data" / "miaojia.sqlite"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _has_column(conn: sqlite3.Connection, table: str, column: str) -> bool:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return any(row[1] == column for row in rows)


def init_db() -> None:
    conn = sqlite3.connect(db_path())
    try:
        conn.executescript(SCHEMA)
        if not _has_column(conn, "users", "nickname"):
            conn.execute("ALTER TABLE users ADD COLUMN nickname TEXT NOT NULL DEFAULT ''")
        if not _has_column(conn, "cats", "family_id"):
            conn.execute("ALTER TABLE cats ADD COLUMN family_id TEXT NOT NULL DEFAULT ''")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_cats_owner_family ON cats(owner_id, family_id)")
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_completions_once_per_day ON completions(owner_id, source_kind, source_id, completed_on)"
        )
        conn.commit()
    finally:
        conn.close()


@contextmanager
def connection() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
