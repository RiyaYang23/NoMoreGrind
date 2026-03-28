"""SQLite database layer for NoMoreGrind.

Provides connection helpers, schema initialization, and basic CRUD wrappers.

This module uses the standard library `sqlite3` and stores the DB file
under `data/nomoregrind.db` relative to the project root.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from typing import Optional, List, Dict, Any


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, 'data')
DB_PATH = os.path.join(DATA_DIR, 'nomoregrind.db')


def _now_iso() -> str:
    """Return current UTC time as ISO 8601 string."""
    return datetime.utcnow().isoformat()


def ensure_db_path() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)


def get_conn(path: Optional[str] = None) -> sqlite3.Connection:
    """Return a sqlite3.Connection with foreign keys enabled.

    Caller is responsible for closing the connection.
    """
    ensure_db_path()
    p = path or DB_PATH
    conn = sqlite3.connect(p)
    # Return rows as dictionaries for convenience
    conn.row_factory = sqlite3.Row
    # Enable foreign key support
    conn.execute('PRAGMA foreign_keys = ON;')
    return conn


def init_db(path: Optional[str] = None) -> None:
    """Create tables if they do not exist."""
    conn = get_conn(path)
    cur = conn.cursor()

    # workspaces
    cur.execute('''
    CREATE TABLE IF NOT EXISTS workspaces (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name_zh TEXT NOT NULL,
        name_en TEXT NOT NULL,
        enabled INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    ''')

    # workspace_apps
    cur.execute('''
    CREATE TABLE IF NOT EXISTS workspace_apps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        workspace_id INTEGER NOT NULL,
        user_input TEXT NOT NULL,
        normalized_name TEXT NOT NULL,
        process_hint TEXT,
        title_hint TEXT,
        enabled INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        FOREIGN KEY(workspace_id) REFERENCES workspaces(id) ON DELETE CASCADE
    );
    ''')

    # workspace_websites
    cur.execute('''
    CREATE TABLE IF NOT EXISTS workspace_websites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        workspace_id INTEGER NOT NULL,
        user_input TEXT NOT NULL,
        normalized_domain TEXT NOT NULL,
        title_keyword TEXT,
        enabled INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        FOREIGN KEY(workspace_id) REFERENCES workspaces(id) ON DELETE CASCADE
    );
    ''')

    conn.commit()
    conn.close()


# --- Basic CRUD helpers ---
def create_workspace(name_zh: str, name_en: str, enabled: int = 1, path: Optional[str] = None) -> int:
    conn = get_conn(path)
    cur = conn.cursor()
    now = _now_iso()
    cur.execute('''
        INSERT INTO workspaces (name_zh, name_en, enabled, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (name_zh, name_en, enabled, now, now))
    wid = cur.lastrowid
    conn.commit()
    conn.close()
    return wid


def list_workspaces(path: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_conn(path)
    cur = conn.cursor()
    cur.execute('SELECT * FROM workspaces')
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_workspace(workspace_id: int, path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    conn = get_conn(path)
    cur = conn.cursor()
    cur.execute('SELECT * FROM workspaces WHERE id = ?', (workspace_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def update_workspace_enabled(workspace_id: int, enabled: int, path: Optional[str] = None) -> None:
    conn = get_conn(path)
    cur = conn.cursor()
    cur.execute('UPDATE workspaces SET enabled = ?, updated_at = ? WHERE id = ?',
                (enabled, _now_iso(), workspace_id))
    conn.commit()
    conn.close()


def rename_workspace(workspace_id: int, name_zh: str, name_en: str, path: Optional[str] = None) -> None:
    conn = get_conn(path)
    cur = conn.cursor()
    cur.execute('UPDATE workspaces SET name_zh = ?, name_en = ?, updated_at = ? WHERE id = ?',
                (name_zh, name_en, _now_iso(), workspace_id))
    conn.commit()
    conn.close()


def delete_workspace(workspace_id: int, path: Optional[str] = None) -> None:
    conn = get_conn(path)
    cur = conn.cursor()
    cur.execute('DELETE FROM workspaces WHERE id = ?', (workspace_id,))
    conn.commit()
    conn.close()


def add_workspace_app(workspace_id: int, user_input: str, normalized_name: str, process_hint: Optional[str], title_hint: Optional[str], path: Optional[str] = None) -> int:
    conn = get_conn(path)
    cur = conn.cursor()
    now = _now_iso()
    cur.execute('''
        INSERT INTO workspace_apps (workspace_id, user_input, normalized_name, process_hint, title_hint, enabled, created_at)
        VALUES (?, ?, ?, ?, ?, 1, ?)
    ''', (workspace_id, user_input, normalized_name, process_hint, title_hint, now))
    aid = cur.lastrowid
    conn.commit()
    conn.close()
    return aid


def list_workspace_apps(workspace_id: int, path: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_conn(path)
    cur = conn.cursor()
    cur.execute(
        'SELECT * FROM workspace_apps WHERE workspace_id = ?', (workspace_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def delete_workspace_app(app_id: int, path: Optional[str] = None) -> None:
    conn = get_conn(path)
    cur = conn.cursor()
    cur.execute('DELETE FROM workspace_apps WHERE id = ?', (app_id,))
    conn.commit()
    conn.close()


def add_workspace_website(workspace_id: int, user_input: str, normalized_domain: str, title_keyword: Optional[str], path: Optional[str] = None) -> int:
    conn = get_conn(path)
    cur = conn.cursor()
    now = _now_iso()
    cur.execute('''
        INSERT INTO workspace_websites (workspace_id, user_input, normalized_domain, title_keyword, enabled, created_at)
        VALUES (?, ?, ?, ?, 1, ?)
    ''', (workspace_id, user_input, normalized_domain, title_keyword, now))
    wid = cur.lastrowid
    conn.commit()
    conn.close()
    return wid


def list_workspace_websites(workspace_id: int, path: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_conn(path)
    cur = conn.cursor()
    cur.execute(
        'SELECT * FROM workspace_websites WHERE workspace_id = ?', (workspace_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def delete_workspace_website(website_id: int, path: Optional[str] = None) -> None:
    conn = get_conn(path)
    cur = conn.cursor()
    cur.execute('DELETE FROM workspace_websites WHERE id = ?', (website_id,))
    conn.commit()
    conn.close()


def get_enabled_matching_rules(path: Optional[str] = None) -> Dict[str, List[Dict[str, Any]]]:
    """Return enabled app and website rules for runtime matching.

    Returns a dict with keys 'apps' and 'websites'.
    Each entry is a dict from the corresponding table.
    """
    conn = get_conn(path)
    cur = conn.cursor()
    cur.execute('SELECT * FROM workspace_apps WHERE enabled = 1')
    apps = [dict(r) for r in cur.fetchall()]
    cur.execute('SELECT * FROM workspace_websites WHERE enabled = 1')
    websites = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {'apps': apps, 'websites': websites}
