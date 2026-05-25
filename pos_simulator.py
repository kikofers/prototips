import json
from datetime import datetime, timezone
import requests

FP_URL = "http://localhost:3000"
IVID_URL = "http://localhost:4000"


resp = requests.post(f"{FP_URL}/admin/initialize")
data = resp.json()

print(f"Kase reģistrēta ar nr.: {data['cash_register_no']}.\n")

now = datetime.now(timezone.utc).isoformat()
resp = requests.post(f"{FP_URL}/documents", json={
    "document_type": "fiscalDay",
    "document_datetime": now,
})

data = resp.json()

print("Pirmais dokuments reģistrēts:")
print(f" - Dokumenta nr.: {data['document_number']}")
print(f" - Paraksta datums: {data['signature_datetime']}")
print(f" - Informācijas bloks: {data['document_info_block']}\n")


now = datetime.now(timezone.utc).isoformat()
resp = requests.post(f"{FP_URL}/documents", json={
    "document_type": "fiscalReceipt",
    "document_datetime": now,
    "total_sales_amount": 12.10,
    "total_sales_tax_amount": 2.10,
    "tax_rate": "21",
    "tax_amount": 2.10,
    "sales_amount_after_tax": 12.10,
    "total_amount_to_pay": 12.10,
    "payment_type": "1",
    "paid_amount": 12.10,
})

data = resp.json()
receipt_document_number = data["document_number"]

print("Fiskālais dokuments reģistrēts:")
print(f" - Dokumenta nr.: {data['document_number']}")
print(f" - Paraksta datums: {data['signature_datetime']}")
print(f" - Paraksts: {data['document_signature']}")
print(f" - Informācijas bloks: {data['document_info_block']}\n")


resp = requests.get(f"{IVID_URL}/validate/{receipt_document_number}")
data = resp.json()
print(f"Validācijas statuss: {data['status']}\n")


print("Dokumenta validācija no patērētāja puses:")

resp = requests.get(f"http://localhost:5000/documents/{receipt_document_number}")
data = resp.json()
doc = data["document"]
signature_valid = data["signature_valid"]

print(f" - Dokumenta nr.: {doc['document_number']}")
print(f" - Nodokļu maksātāja kods: {doc['registration_number']}")
print(f" - Summa: {doc['total_sales_amount']}")
print(f" - Datums: {doc['document_datetime']}")
print(f" - Paraksts derīgs: {signature_valid}\n")

if signature_valid:
    print("Dokuments ir derīgs. i.VID paraksts ir validēts.")
    print("Vēlamais scenārijs pabeigts. Visi iesaistītie moduļi un minimālā funkcionalitāte darbojas.")
else:
    print("Dokuments nav derīgs.")
