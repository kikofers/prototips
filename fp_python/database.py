import os
import sqlite3
from typing import Optional

DB_PATH = "fp/fp.db"


class Database:
    def __init__(self):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        self._init_db()

    def _connect(self):
        return sqlite3.connect(DB_PATH)

    def _init_db(self):
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS registration (
                    id                  INTEGER PRIMARY KEY DEFAULT 1,
                    cash_register_no    TEXT,
                    fiscal_data_server  TEXT,
                    initialized         INTEGER DEFAULT 0
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS counters (
                    id                      INTEGER PRIMARY KEY DEFAULT 1,
                    last_document_number    INTEGER DEFAULT 0,
                    last_fiscal_day_number  INTEGER DEFAULT 0,
                    last_receipt_in_day     INTEGER DEFAULT 0
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS hash_chain (
                    document_type   TEXT PRIMARY KEY,
                    last_hash       TEXT
                )
            """)
            conn.execute("INSERT OR IGNORE INTO registration (id) VALUES (1)")
            conn.execute("INSERT OR IGNORE INTO counters (id) VALUES (1)")
            conn.commit()

    def is_initialized(self) -> bool:
        with self._connect() as conn:
            row = conn.execute("SELECT initialized FROM registration WHERE id = 1").fetchone()
            return bool(row and row[0])

    def save_registration(self, cash_register_no: str, fiscal_data_server: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE registration SET cash_register_no = ?, fiscal_data_server = ?, initialized = 1 WHERE id = 1",
                (cash_register_no, fiscal_data_server),
            )
            conn.commit()

    def get_registration(self) -> dict:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT cash_register_no, fiscal_data_server FROM registration WHERE id = 1"
            ).fetchone()
            return {"cash_register_no": row[0], "fiscal_data_server": row[1]}

    def next_document_number(self) -> int:
        with self._connect() as conn:
            conn.execute(
                "UPDATE counters SET last_document_number = last_document_number + 1 WHERE id = 1"
            )
            conn.commit()
            return conn.execute(
                "SELECT last_document_number FROM counters WHERE id = 1"
            ).fetchone()[0]

    def next_fiscal_day_number(self) -> int:
        with self._connect() as conn:
            conn.execute(
                "UPDATE counters SET last_fiscal_day_number = last_fiscal_day_number + 1 WHERE id = 1"
            )
            conn.commit()
            return conn.execute(
                "SELECT last_fiscal_day_number FROM counters WHERE id = 1"
            ).fetchone()[0]

    def next_receipt_in_day(self) -> int:
        with self._connect() as conn:
            conn.execute(
                "UPDATE counters SET last_receipt_in_day = last_receipt_in_day + 1 WHERE id = 1"
            )
            conn.commit()
            return conn.execute(
                "SELECT last_receipt_in_day FROM counters WHERE id = 1"
            ).fetchone()[0]

    def get_last_hash(self, document_type: str) -> Optional[str]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT last_hash FROM hash_chain WHERE document_type = ?",
                (document_type,),
            ).fetchone()
            return row[0] if row else None

    def save_hash(self, document_type: str, hash_value: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO hash_chain (document_type, last_hash) VALUES (?, ?)",
                (document_type, hash_value),
            )
            conn.commit()

    def get_counters(self) -> dict:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT last_document_number, last_fiscal_day_number, last_receipt_in_day FROM counters WHERE id = 1"
            ).fetchone()
            return {
                "last_document_number": row[0],
                "last_fiscal_day_number": row[1],
                "last_receipt_in_day": row[2],
            }
