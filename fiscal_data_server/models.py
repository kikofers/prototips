from typing import Optional
from pydantic import BaseModel


class StoredDocument(BaseModel):
    document_number: int
    document_datetime: str
    document_hash: str
    document_signature: str
    document_info_block: str
    signature_datetime: str
    document_type: str
    registration_number: str
    cash_register_no: str
    location_uid: str

    total_sales_amount: Optional[float] = None
    total_sales_tax_amount: Optional[float] = None
    tax_rate: Optional[str] = None
    tax_amount: Optional[float] = None
    sales_amount_after_tax: Optional[float] = None
    total_amount_to_pay: Optional[float] = None
    payment_type: Optional[str] = None
    paid_amount: Optional[float] = None


class StoreDocumentResponse(BaseModel):
    stored: bool
    document_number: int


class ValidationResult(BaseModel):
    status: str


class DocumentValidationResponse(BaseModel):
    document: StoredDocument
    signature_valid: bool
