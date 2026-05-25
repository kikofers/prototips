import base64
import hashlib
import json
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
import requests
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from cryptography.hazmat.primitives import serialization
import crypto
import registry
from models import (DocumentInfo, RegisterRequest, RegisterResponse, SubmitDocumentRequest, SubmitDocumentResponse, ValidationResult,)

FISCAL_DATA_SERVER_URL = "http://localhost:5000"
NEXT_REGISTRATION_NUMBER = 1
NS = {"vf": "http://vf.ieka.vmi.lt/payload"}
app = FastAPI()


@app.post("/register", response_model=RegisterResponse)
def register_cash_register(req: RegisterRequest):
    global NEXT_REGISTRATION_NUMBER
    cash_register_no = f"CR-{NEXT_REGISTRATION_NUMBER:03d}"
    NEXT_REGISTRATION_NUMBER += 1
    registry.register(cash_register_no, req.taxpayer_code, FISCAL_DATA_SERVER_URL, req.location_uid)
    return RegisterResponse(cash_register_no=cash_register_no, fiscal_data_server_url=FISCAL_DATA_SERVER_URL)


@app.post("/document", response_model=SubmitDocumentResponse)
def submit_document(req: SubmitDocumentRequest):
    xml_bytes = base64.b64decode(req.package_document)
    root = ET.fromstring(xml_bytes.decode("utf-8"))

    cash_register_no = root.find("vf:packageHeader/vf:cashRegisterRegistrationNo", NS).text
    registration_number = root.find("vf:packageHeader/vf:registrationNumber", NS).text

    document_element = root.find("vf:document", NS)
    document_number = int(document_element.find("vf:documentHeader/vf:documentNumber", NS).text)
    document_datetime = document_element.find("vf:documentHeader/vf:documentDateTime", NS).text
    document_hash = document_element.find("vf:documentHeader/vf:documentHash", NS).text
    previous_doc_hash = document_element.find("vf:documentHeader/vf:previousDocumentHash", NS).text
    location_uid = document_element.find("vf:documentHeader/vf:location/vf:locationUID", NS).text

    if document_element.find("vf:receipt", NS) is not None:
        document_type = "fiscalReceipt"
    else:
        document_type = "fiscalDay"

    register_entry = registry.get_register(cash_register_no)
    if register_entry is None:
        return SubmitDocumentResponse(
            operation_status="ERROR",
            message="Cash register not registered.",
            document_info=None,
        )

    body = {
        "document_number": document_number,
        "document_datetime": document_datetime,
        "document_type": document_type,
        "registration_number": registration_number,
        "cash_register_no": cash_register_no,
        "location_uid": location_uid,
        "total_sales_amount": None,
        "total_sales_tax_amount": None,
        "tax_rate": None,
        "tax_amount": None,
        "sales_amount_after_tax": None,
        "total_amount_to_pay": None,
        "payment_type": None,
        "paid_amount": None,
    }

    if document_type == "fiscalReceipt":
        receipt = document_element.find("vf:receipt", NS)
        sales_data = receipt.find("vf:documentFiscalAmounts/vf:salesOperationData", NS)
        assert sales_data is not None
        body["total_sales_amount"] = float(sales_data.find("vf:totalSalesAmount", NS).text)
        body["total_sales_tax_amount"] = float(sales_data.find("vf:totalSalesTaxAmount", NS).text)
        tax_line = sales_data.find("vf:salesOperationTaxDetails/vf:salesOperationTaxLine", NS)
        body["tax_rate"] = tax_line.find("vf:taxRate", NS).text
        body["tax_amount"] = float(tax_line.find("vf:taxAmount", NS).text)
        body["sales_amount_after_tax"] = float(tax_line.find("vf:salesAmountAfterTax", NS).text)
        payments = receipt.find("vf:receiptPayments", NS)
        body["total_amount_to_pay"] = float(payments.find("vf:totalAmountToPay", NS).text)
        payment_detail = payments.find("vf:paymentDetails/vf:paymentDetail", NS)
        body["payment_type"] = payment_detail.find("vf:paymentType", NS).text
        body["paid_amount"] = float(payment_detail.find("vf:paidAmountNatCur", NS).text)

    computed_hash = base64.b64encode(
        hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':')).encode("utf-8")).digest()
    ).decode()
    if computed_hash != document_hash:
        return SubmitDocumentResponse(
            operation_status="ERROR",
            message="Document hash verification failed.",
            document_info=None,
        )

    last_hash = registry.get_last_hash(cash_register_no, document_type)
    if last_hash is not None:
        if previous_doc_hash != last_hash:
            return SubmitDocumentResponse(
                operation_status="ERROR",
                message="Hash chain verification failed.",
                document_info=None,
            )
    else:
        if previous_doc_hash != document_hash:
            return SubmitDocumentResponse(
                operation_status="ERROR",
                message="First document hash mismatch.",
                document_info=None,
            )

    document_info_block = f"{cash_register_no}|{document_number}|{document_datetime}|{document_hash}"
    document_signature = crypto.sign(document_info_block)
    signature_datetime = datetime.now(timezone.utc).isoformat()

    registry.update_last_hash(cash_register_no, document_type, document_hash)

    stored_doc = {
        **body,
        "document_hash": document_hash,
        "document_signature": document_signature,
        "document_info_block": document_info_block,
        "signature_datetime": signature_datetime,
    }

    requests.post(f"{FISCAL_DATA_SERVER_URL}/documents", json=stored_doc)

    return SubmitDocumentResponse(
        operation_status="SUCCESS",
        message="",
        document_info=DocumentInfo(
            document_number=document_number,
            document_info_block=document_info_block,
            document_signature=document_signature,
            signature_datetime=signature_datetime,
        ),
    )


@app.get("/public-key")
def get_public_key():
    pem = crypto._private_key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return {"public_key": pem}


@app.get("/validate/{document_number}", response_model=ValidationResult)
def validate_document(document_number: int):
    response = requests.get(f"{FISCAL_DATA_SERVER_URL}/documents/{document_number}")
    if response.status_code == 404:
        return JSONResponse(status_code=404, content={"status": "TAMPERED"})

    doc_dict = response.json()["document"]
    stored_hash = doc_dict["document_hash"]

    excluded = {"document_hash", "document_signature", "document_info_block", "signature_datetime"}
    body = {k: v for k, v in doc_dict.items() if k not in excluded}
    canonical = json.dumps(body, sort_keys=True, separators=(',', ':'))
    recomputed_hash = base64.b64encode(hashlib.sha256(canonical.encode("utf-8")).digest()).decode()

    if recomputed_hash == stored_hash:
        return ValidationResult(status="VALID")
    return ValidationResult(status="TAMPERED")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=4000, reload=True)
