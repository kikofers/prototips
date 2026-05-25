use rusqlite::{params, Connection};
use crate::models::StatusResponse;

pub struct Database {
    conn: Connection,
}

impl Database {
    pub fn new(path: &str) -> Self {
        if let Some(parent) = std::path::Path::new(path).parent() {
            std::fs::create_dir_all(parent).unwrap();
        }
        let conn = Connection::open(path).unwrap();
        conn.execute_batch(
            "CREATE TABLE IF NOT EXISTS registration (
                id                  INTEGER PRIMARY KEY DEFAULT 1,
                cash_register_no    TEXT,
                fiscal_data_server  TEXT,
                initialized         INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS counters (
                id                      INTEGER PRIMARY KEY DEFAULT 1,
                last_document_number    INTEGER DEFAULT 0,
                last_fiscal_day_number  INTEGER DEFAULT 0,
                last_receipt_in_day     INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS hash_chain (
                document_type   TEXT PRIMARY KEY,
                last_hash       TEXT
            );
            INSERT OR IGNORE INTO registration (id) VALUES (1);
            INSERT OR IGNORE INTO counters (id) VALUES (1);",
        )
        .unwrap();
        Database { conn }
    }

    pub fn is_initialized(&self) -> bool {
        let v: i64 = self
            .conn
            .query_row(
                "SELECT initialized FROM registration WHERE id = 1",
                [],
                |row| row.get(0),
            )
            .unwrap_or(0);
        v != 0
    }

    pub fn save_registration(&self, cash_register_no: &str, fiscal_data_server: &str) {
        self.conn
            .execute(
                "UPDATE registration SET cash_register_no = ?1, fiscal_data_server = ?2, initialized = 1 WHERE id = 1",
                params![cash_register_no, fiscal_data_server],
            )
            .unwrap();
    }

    pub fn get_registration(&self) -> (String, String) {
        self.conn
            .query_row(
                "SELECT cash_register_no, fiscal_data_server FROM registration WHERE id = 1",
                [],
                |row| {
                    Ok((
                        row.get::<_, Option<String>>(0)?.unwrap_or_default(),
                        row.get::<_, Option<String>>(1)?.unwrap_or_default(),
                    ))
                },
            )
            .unwrap()
    }

    fn increment_counter(&self, column: &str) -> i64 {
        self.conn
            .execute(
                &format!("UPDATE counters SET {column} = {column} + 1 WHERE id = 1"),
                [],
            )
            .unwrap();
        self.conn
            .query_row(
                &format!("SELECT {column} FROM counters WHERE id = 1"),
                [],
                |row| row.get(0),
            )
            .unwrap()
    }

    pub fn next_document_number(&self) -> i64 {
        self.increment_counter("last_document_number")
    }

    pub fn next_fiscal_day_number(&self) -> i64 {
        self.increment_counter("last_fiscal_day_number")
    }

    pub fn next_receipt_in_day(&self) -> i64 {
        self.increment_counter("last_receipt_in_day")
    }

    pub fn get_last_fiscal_day_number(&self) -> i64 {
        self.conn
            .query_row(
                "SELECT last_fiscal_day_number FROM counters WHERE id = 1",
                [],
                |row| row.get(0),
            )
            .unwrap()
    }

    pub fn get_last_hash(&self, document_type: &str) -> Option<String> {
        self.conn
            .query_row(
                "SELECT last_hash FROM hash_chain WHERE document_type = ?1",
                params![document_type],
                |row| row.get(0),
            )
            .ok()
    }

    pub fn save_hash(&self, document_type: &str, hash_value: &str) {
        self.conn
            .execute(
                "INSERT OR REPLACE INTO hash_chain (document_type, last_hash) VALUES (?1, ?2)",
                params![document_type, hash_value],
            )
            .unwrap();
    }

    pub fn get_status(&self) -> StatusResponse {
        let initialized = self.is_initialized();
        let (cash_register_no, fiscal_data_server) = if initialized {
            let (cr, fs) = self.get_registration();
            (Some(cr), Some(fs))
        } else {
            (None, None)
        };
        let (last_doc, last_day, last_receipt): (i64, i64, i64) = self
            .conn
            .query_row(
                "SELECT last_document_number, last_fiscal_day_number, last_receipt_in_day FROM counters WHERE id = 1",
                [],
                |row| Ok((row.get(0)?, row.get(1)?, row.get(2)?)),
            )
            .unwrap();
        StatusResponse {
            initialized,
            cash_register_no,
            fiscal_data_server,
            last_document_number: last_doc,
            last_fiscal_day_number: last_day,
            last_receipt_in_day: last_receipt,
            last_hash_fiscal_day: self.get_last_hash("fiscalDay"),
            last_hash_fiscal_receipt: self.get_last_hash("fiscalReceipt"),
        }
    }
}
