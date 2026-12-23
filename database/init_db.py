"""
Database initialization script for ShopSphere SQLite database (shopsphere.db).
Owner: Member 1 (Project Architecture, Database & Integration)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db_connection import SCHEMA_PATH, get_connection, get_db_path, get_table_counts


def init_database(db_path: Optional[str | Path] = None, reset: bool = False) -> Path:
    """Create or verify the ShopSphere SQLite database schema and indexes."""
    target = get_db_path(db_path)
    if reset and target.exists():
        target.unlink()

    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Schema file not found: {SCHEMA_PATH}")

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = get_connection(target)
    try:
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()

    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize ShopSphere SQLite database.")
    parser.add_argument("--db-path", type=str, default=None, help="Custom path to shopsphere.db")
    parser.add_argument("--reset", action="store_true", help="Drop and recreate the database file")
    args = parser.parse_args()

    db_file = init_database(db_path=args.db_path, reset=args.reset)
    conn = get_connection(db_file)
    try:
        counts = get_table_counts(conn)
    finally:
        conn.close()

    print(f"[OK] Initialized database at: {db_file}")
    for table, count in counts.items():
        print(f"     - {table:<24}: {count} rows")


if __name__ == "__main__":
    main()
