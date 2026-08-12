import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS retrievals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doi TEXT NOT NULL,
    status TEXT NOT NULL,
    method TEXT,
    source_url TEXT,
    file_path TEXT,
    error TEXT,
    publisher TEXT,
    domain TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS strategies (
    domain TEXT NOT NULL,
    method TEXT NOT NULL,
    success_count INTEGER NOT NULL DEFAULT 0,
    failure_count INTEGER NOT NULL DEFAULT 0,
    last_success TEXT,
    last_failure TEXT,
    PRIMARY KEY (domain, method)
);

CREATE TABLE IF NOT EXISTS manual_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doi TEXT NOT NULL,
    url TEXT,
    publisher TEXT,
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    notes TEXT,
    created_at TEXT NOT NULL,
    resolved_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_retrievals_doi ON retrievals(doi);
CREATE INDEX IF NOT EXISTS idx_retrievals_domain ON retrievals(domain);
CREATE INDEX IF NOT EXISTS idx_manual_tasks_status ON manual_tasks(status);
"""

class Database:
    def __init__(self, path: Path = DB_PATH):
        self.path = path
        self._init()

    def _connect(self):
        return sqlite3.connect(self.path)

    def _init(self):
        with self._connect() as con:
            con.executescript(SCHEMA)

    def record_retrieval(self, doi, status, method=None, source_url=None,
                         file_path=None, error=None, publisher=None, domain=None):
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as con:
            con.execute(
                """INSERT INTO retrievals
                (doi,status,method,source_url,file_path,error,publisher,domain,created_at)
                VALUES (?,?,?,?,?,?,?,?,?)""",
                (doi, status, method, source_url, file_path, error,
                 publisher, domain, now)
            )

    def update_strategy(self, domain, method, success: bool):
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as con:
            row = con.execute(
                "SELECT success_count, failure_count FROM strategies WHERE domain=? AND method=?",
                (domain, method)
            ).fetchone()
            if row is None:
                con.execute(
                    """INSERT INTO strategies
                    (domain,method,success_count,failure_count,last_success,last_failure)
                    VALUES (?,?,?,?,?,?)""",
                    (domain, method, int(success), int(not success),
                     now if success else None,
                     None if success else now)
                )
            else:
                success_count, failure_count = row
                con.execute(
                    """UPDATE strategies
                    SET success_count=?, failure_count=?,
                        last_success=COALESCE(?, last_success),
                        last_failure=COALESCE(?, last_failure)
                    WHERE domain=? AND method=?""",
                    (success_count + int(success),
                     failure_count + int(not success),
                     now if success else None,
                     None if success else now,
                     domain, method)
                )

    def strategy_rows(self, domain=None):
        with self._connect() as con:
            if domain:
                return con.execute(
                    "SELECT domain,method,success_count,failure_count,last_success,last_failure "
                    "FROM strategies WHERE domain=? ORDER BY success_count DESC",
                    (domain,)
                ).fetchall()
            return con.execute(
                "SELECT domain,method,success_count,failure_count,last_success,last_failure "
                "FROM strategies ORDER BY domain, success_count DESC"
            ).fetchall()

    def add_manual_task(self, doi, url, reason, publisher=None):
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as con:
            cur = con.execute(
                """INSERT INTO manual_tasks
                (doi,url,publisher,reason,status,created_at)
                VALUES (?,?,?,?,?,?)""",
                (doi, url, publisher, reason, "pending", now)
            )
            return cur.lastrowid

    def pending_manual_tasks(self):
        with self._connect() as con:
            con.row_factory = sqlite3.Row
            rows = con.execute(
                """SELECT id,doi,url,publisher,reason,status,notes,created_at,resolved_at
                   FROM manual_tasks
                   WHERE status='pending'
                   ORDER BY id"""
            ).fetchall()
            return [dict(r) for r in rows]

    def resolve_manual_task(self, task_id, status="resolved", notes=None):
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as con:
            con.execute(
                """UPDATE manual_tasks
                   SET status=?, notes=?, resolved_at=?
                   WHERE id=?""",
                (status, notes, now, task_id)
            )

    def stats(self):
        with self._connect() as con:
            total = con.execute("SELECT COUNT(*) FROM retrievals").fetchone()[0]
            success = con.execute(
                "SELECT COUNT(*) FROM retrievals WHERE status='success'"
            ).fetchone()[0]
            failed = con.execute(
                "SELECT COUNT(*) FROM retrievals WHERE status='failed'"
            ).fetchone()[0]
            pending = con.execute(
                "SELECT COUNT(*) FROM manual_tasks WHERE status='pending'"
            ).fetchone()[0]
        return {"total": total, "success": success, "failed": failed,
                "manual_pending": pending}
