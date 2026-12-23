"""
Central SQLite database connection helper for ShopSphere.
Owner: Member 1 (Project Architecture, Database & Integration)
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "database" / "shopsphere.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_db_path(db_path: Optional[str | os.PathLike] = None) -> Path:
    """Resolve the database path from argument, environment, or default."""
    if db_path is not None:
        return Path(db_path)
    env_path = os.environ.get("SHOPSPHERE_DB_PATH")
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_PATH


def get_connection(db_path: Optional[str | os.PathLike] = None) -> sqlite3.Connection:
    """Open a SQLite connection with foreign keys enabled and dict-like rows."""
    target = get_db_path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def get_table_counts(conn: sqlite3.Connection) -> dict[str, int]:
    """Return row counts for all core application tables."""
    tables = [
        "Customers",
        "Products",
        "Product_Mapping",
        "Orders",
        "Order_Items",
        "Payments",
        "Deliveries",
        "ETL_Metadata",
        "ETL_Load_Log",
        "Source_Record_Checksums",
    ]
    counts: dict[str, int] = {}
    for table in tables:
        try:
            row = conn.execute(f"SELECT COUNT(*) AS cnt FROM {table}").fetchone()
            counts[table] = int(row["cnt"]) if row else 0
        except sqlite3.OperationalError:
            counts[table] = -1
    return counts
