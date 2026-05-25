import json
import os
from typing import Optional
from models import StoredDocument

DATA_FILE = "fiscal_data_server/data/documents.json"


class DocumentStorage:
    def __init__(self):
        os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
        if not os.path.exists(DATA_FILE):
            with open(DATA_FILE, "w") as f:
                json.dump([], f)

    def _read(self) -> list[dict]:
        with open(DATA_FILE, "r") as f:
            return json.load(f)

    def _write(self, documents: list[dict]) -> None:
        with open(DATA_FILE, "w") as f:
            json.dump(documents, f, indent=2)

    def append(self, document: StoredDocument) -> None:
        documents = self._read()
        documents.append(document.model_dump())
        self._write(documents)

    def get_by_document_number(self, document_number: int) -> Optional[StoredDocument]:
        for doc in self._read():
            if doc["document_number"] == document_number:
                return StoredDocument(**doc)
        return None

    def get_all(self, from_dt: Optional[str], to_dt: Optional[str]) -> list[StoredDocument]:
        documents = self._read()
        if from_dt:
            documents = [d for d in documents if d["document_datetime"] >= from_dt]
        if to_dt:
            documents = [d for d in documents if d["document_datetime"] <= to_dt]
        return [StoredDocument(**d) for d in documents]
