import base64
from typing import Optional
import requests
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from fastapi import FastAPI, HTTPException, Query
from models import DocumentValidationResponse, StoredDocument, StoreDocumentResponse
from storage import DocumentStorage

app = FastAPI()
storage = DocumentStorage()


@app.post("/documents", response_model=StoreDocumentResponse)
def store_document(document: StoredDocument):
    storage.append(document)
    return StoreDocumentResponse(stored=True, document_number=document.document_number)


@app.get("/documents/{document_number}", response_model=DocumentValidationResponse)
def get_document(document_number: int):
    document = storage.get_by_document_number(document_number)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    public_key_pem = requests.get("http://localhost:4000/public-key").json()["public_key"]
    public_key = load_pem_public_key(public_key_pem.encode())
    signature_bytes = base64.b64decode(document.document_signature)
    message = document.document_info_block.encode("utf-8")
    try:
        public_key.verify(signature_bytes, message, padding.PKCS1v15(), hashes.SHA256())
        signature_valid = True
    except Exception:
        signature_valid = False

    return DocumentValidationResponse(document=document, signature_valid=signature_valid)


@app.get("/documents", response_model=list[StoredDocument])
def list_documents(
    from_dt: Optional[str] = Query(default=None),
    to_dt: Optional[str] = Query(default=None),
):
    return storage.get_all(from_dt=from_dt, to_dt=to_dt)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=5000, reload=True)
