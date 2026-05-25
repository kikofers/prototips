from typing import Optional
from pydantic import BaseModel


class RegisterRequest(BaseModel):
    taxpayer_code: str
    software_company_name: str
    software_name: str
    software_version: str
    location_uid: str


class RegisterResponse(BaseModel):
    cash_register_no: str
    fiscal_data_server_url: str


class SubmitDocumentRequest(BaseModel):
    package_document: str
    request_number: str
    request_datetime: str


class DocumentInfo(BaseModel):
    document_number: int
    document_info_block: str
    document_signature: str
    signature_datetime: str


class SubmitDocumentResponse(BaseModel):
    operation_status: str
    message: str
    document_info: Optional[DocumentInfo] = None


class ValidationResult(BaseModel):
    status: str
