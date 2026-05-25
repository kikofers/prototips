import base64
import hashlib
import json
import xml.etree.ElementTree as ET

NS = "http://vf.ieka.vmi.lt/payload"
ET.register_namespace("", NS)
ET.register_namespace("xsi", "http://www.w3.org/2001/XMLSchema-instance")


def _sub(parent, tag, text=None):
    el = ET.SubElement(parent, f"{{{NS}}}{tag}")
    if text is not None:
        el.text = str(text)
    return el


def compute_document_hash(body: dict) -> str:
    canonical = json.dumps(body, sort_keys=True, separators=(',', ':'))
    digest = hashlib.sha256(canonical.encode("utf-8")).digest()
    return base64.b64encode(digest).decode()


def build_package_document(params: dict) -> str:
    root = ET.Element(f"{{{NS}}}packageDocument")
    root.set("xmlns:xsi", "http://www.w3.org/2001/XMLSchema-instance")

    ph = _sub(root, "packageHeader")
    _sub(ph, "registrationNumber", params["registration_number"])
    _sub(ph, "cashRegisterRegistrationNo", params["cash_register_no"])
    _sub(ph, "softwareCompanyName", "PrototypeCo")
    _sub(ph, "softwareName", "FiscalPrototype")
    _sub(ph, "softwareVersion", "1.0")
    _sub(ph, "fileVersion", "i.EKA VF 1.2.")

    doc = _sub(root, "document")

    dh = _sub(doc, "documentHeader")
    _sub(dh, "documentDateTime", params["document_datetime"])
    _sub(dh, "documentNumber", params["document_number"])

    sdtn = _sub(dh, "specificDocumentTypeNumber")
    _sub(sdtn, "fiscalDayNumber", params["fiscal_day_number"])
    if params["document_type"] == "fiscalReceipt" and params.get("receipt_in_day", 0) > 0:
        _sub(sdtn, "receiptNumberInFiscalDay", params["receipt_in_day"])

    _sub(dh, "documentHash", params["document_hash"])
    _sub(dh, "previousDocumentHash", params["previous_document_hash"])

    loc = _sub(dh, "location")
    _sub(loc, "locationUID", params["location_uid"])

    if params["document_type"] == "fiscalReceipt":
        receipt = _sub(doc, "receipt")

        dfa = _sub(receipt, "documentFiscalAmounts")
        sod = _sub(dfa, "salesOperationData")
        _sub(sod, "totalSalesAmount", params["total_sales_amount"])
        _sub(sod, "totalSalesTaxAmount", params["total_sales_tax_amount"])
        sotd = _sub(sod, "salesOperationTaxDetails")
        sotl = _sub(sotd, "salesOperationTaxLine")
        _sub(sotl, "taxRate", params["tax_rate"])
        _sub(sotl, "taxAmount", params["tax_amount"])
        _sub(sotl, "salesAmountAfterTax", params["sales_amount_after_tax"])

        rp = _sub(receipt, "receiptPayments")
        _sub(rp, "totalAmountToPay", params["total_amount_to_pay"])
        pds = _sub(rp, "paymentDetails")
        pd = _sub(pds, "paymentDetail")
        _sub(pd, "paymentType", params["payment_type"])
        _sub(pd, "paidAmountNatCur", params["paid_amount"])
    else:
        _sub(doc, "fiscalDay")

    return ET.tostring(root, encoding="unicode")
