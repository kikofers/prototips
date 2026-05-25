import base64
from datetime import datetime, timezone
import requests
from fastapi import FastAPI, HTTPException
import document_builder
from database import Database
from models import DocumentInfo, InitializeResponse, StatusResponse, SubmitDocumentRequest

IVID_BASE_URL = "http://localhost:4000"
TAXPAYER_CODE = "LV-TAX-123456"
LOCATION_UID = "LOC-001"
app = FastAPI()
db = Database()


@app.post("/admin/initialize", response_model=InitializeResponse)
def initialize():
    if db.is_initialized():
        reg = db.get_registration()
        return InitializeResponse(
            cash_register_no=reg["cash_register_no"],
            fiscal_data_server=reg["fiscal_data_server"],
        )

    response = requests.post(f"{IVID_BASE_URL}/register", json={
        "taxpayer_code": TAXPAYER_CODE,
        "software_company_name": "PrototypeCo",
        "software_name": "FiscalPrototype",
        "software_version": "1.0",
        "location_uid": LOCATION_UID,
    })
    data = response.json()
    cash_register_no = data["cash_register_no"]
    fiscal_data_server = data["fiscal_data_server_url"]

    db.save_registration(cash_register_no, fiscal_data_server)
    return InitializeResponse(cash_register_no=cash_register_no, fiscal_data_server=fiscal_data_server)


@app.post("/documents", response_model=DocumentInfo)
def submit_document(req: SubmitDocumentRequest):

    if not db.is_initialized():
        raise HTTPException(status_code=400, detail="FP is not initialized.")

    reg = db.get_registration()
    cash_register_no = reg["cash_register_no"]

    document_number = db.next_document_number()

    if req.document_type == "fiscalDay":
        fiscal_day_number = db.next_fiscal_day_number()
        receipt_in_day = 0
    else:
        fiscal_day_number = db.get_counters()["last_fiscal_day_number"]
        receipt_in_day = db.next_receipt_in_day()

    document_datetime = req.document_datetime or datetime.now(timezone.utc).isoformat()

    body = {
        "document_number": document_number,
        "document_datetime": document_datetime,
        "document_type": req.document_type,
        "registration_number": TAXPAYER_CODE,
        "cash_register_no": cash_register_no,
        "location_uid": LOCATION_UID,
        "total_sales_amount": req.total_sales_amount,
        "total_sales_tax_amount": req.total_sales_tax_amount,
        "tax_rate": req.tax_rate,
        "tax_amount": req.tax_amount,
        "sales_amount_after_tax": req.sales_amount_after_tax,
        "total_amount_to_pay": req.total_amount_to_pay,
        "payment_type": req.payment_type,
        "paid_amount": req.paid_amount,
    }
    document_hash = document_builder.compute_document_hash(body)

    previous_document_hash = db.get_last_hash(req.document_type)
    if previous_document_hash is None:
        previous_document_hash = document_hash

    xml_str = document_builder.build_package_document({
        "registration_number": TAXPAYER_CODE,
        "cash_register_no": cash_register_no,
        "document_number": document_number,
        "document_datetime": document_datetime,
        "fiscal_day_number": fiscal_day_number,
        "receipt_in_day": receipt_in_day,
        "document_type": req.document_type,
        "document_hash": document_hash,
        "previous_document_hash": previous_document_hash,
        "location_uid": LOCATION_UID,
        "total_sales_amount": req.total_sales_amount,
        "total_sales_tax_amount": req.total_sales_tax_amount,
        "tax_rate": req.tax_rate,
        "tax_amount": req.tax_amount,
        "sales_amount_after_tax": req.sales_amount_after_tax,
        "total_amount_to_pay": req.total_amount_to_pay,
        "payment_type": req.payment_type,
        "paid_amount": req.paid_amount,
    })

    package_document_b64 = base64.b64encode(xml_str.encode("utf-8")).decode()

    request_datetime = datetime.now(timezone.utc).isoformat()
    ivid_response = requests.post(f"{IVID_BASE_URL}/document", json={
        "package_document": package_document_b64,
        "request_number": f"{cash_register_no}-{document_number}",
        "request_datetime": request_datetime,
    })
    ivid_data = ivid_response.json()

    if ivid_data.get("operation_status") != "SUCCESS":
        raise HTTPException(status_code=400, detail=ivid_data.get("message", "i.VID error"))

    db.save_hash(req.document_type, document_hash)

    doc_info = ivid_data["document_info"]
    return DocumentInfo(
        document_number=doc_info["document_number"],
        document_info_block=doc_info["document_info_block"],
        document_signature=doc_info["document_signature"],
        signature_datetime=doc_info["signature_datetime"],
    )


@app.get("/status", response_model=StatusResponse)
def get_status():
    initialized = db.is_initialized()
    reg = db.get_registration() if initialized else None
    counters = db.get_counters()
    return StatusResponse(
        initialized=initialized,
        cash_register_no=reg["cash_register_no"] if reg else None,
        fiscal_data_server=reg["fiscal_data_server"] if reg else None,
        last_document_number=counters["last_document_number"],
        last_fiscal_day_number=counters["last_fiscal_day_number"],
        last_receipt_in_day=counters["last_receipt_in_day"],
        last_hash_fiscal_day=db.get_last_hash("fiscalDay"),
        last_hash_fiscal_receipt=db.get_last_hash("fiscalReceipt"),
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=3000, reload=True)
