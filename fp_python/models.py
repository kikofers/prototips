from typing import Optional
from pydantic import BaseModel


class InitializeResponse(BaseModel):
    cash_register_no: str
    fiscal_data_server: str


class SubmitDocumentRequest(BaseModel):
    document_type: str
    document_datetime: Optional[str] = None
    total_sales_amount: Optional[float] = None
    total_sales_tax_amount: Optional[float] = None
    tax_rate: Optional[str] = None
    tax_amount: Optional[float] = None
    sales_amount_after_tax: Optional[float] = None
    total_amount_to_pay: Optional[float] = None
    payment_type: Optional[str] = None
    paid_amount: Optional[float] = None


class DocumentInfo(BaseModel):
    document_number: int
    document_info_block: str
    document_signature: str
    signature_datetime: str


class StatusResponse(BaseModel):
    initialized: bool
    cash_register_no: Optional[str] = None
    fiscal_data_server: Optional[str] = None
    last_document_number: int
    last_fiscal_day_number: int
    last_receipt_in_day: int
    last_hash_fiscal_day: Optional[str] = None
    last_hash_fiscal_receipt: Optional[str] = None
