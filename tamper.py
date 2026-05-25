import json
import sys
import requests

STORAGE_FILE = "fiscal_data_server/data/documents.json"
IVID_URL = "http://localhost:4000"
TARGET_DOCUMENT_NUMBER = 2


resp = requests.get(f"{IVID_URL}/validate/{TARGET_DOCUMENT_NUMBER}")
data = resp.json()

print(f"Dokumenta sākotnējais statuss: {data['status']}")

resp = requests.get(f"http://localhost:5000/documents/{TARGET_DOCUMENT_NUMBER}")
data = resp.json()
doc = data["document"]
signature_valid = data["signature_valid"]
print(f" - Dokumenta nr.: {doc['document_number']}")
print(f" - Nodokļu maksātāja kods: {doc['registration_number']}")
print(f" - Summa: {doc['total_sales_amount']}")
print(f" - Datums: {doc['document_datetime']}")
print(f" - Paraksts derīgs: {signature_valid}\n")

with open(STORAGE_FILE, "r") as f:
    documents = json.load(f)

target = next((d for d in documents if d["document_number"] == TARGET_DOCUMENT_NUMBER), None)
if target is None:
    print(f"Dokuments nr. {TARGET_DOCUMENT_NUMBER} nav atrasts!")
    sys.exit(1)

target["total_sales_amount"] = 0.01

with open(STORAGE_FILE, "w") as f:
    json.dump(documents, f, indent=2)

print(f"Dokuments nr. {TARGET_DOCUMENT_NUMBER} veiksmīgi modificēts!\n")

resp = requests.get(f"{IVID_URL}/validate/{TARGET_DOCUMENT_NUMBER}")
data = resp.json()

print(f"Dokumenta statuss pēc modifikācijas: {data['status']}")

resp = requests.get(f"http://localhost:5000/documents/{TARGET_DOCUMENT_NUMBER}")
data = resp.json()
doc = data["document"]
signature_valid = data["signature_valid"]
print(f" - Dokumenta nr.: {doc['document_number']}")
print(f" - Nodokļu maksātāja kods: {doc['registration_number']}")
print(f" - Summa: {doc['total_sales_amount']}")
print(f" - Datums: {doc['document_datetime']}")
print(f" - Paraksts derīgs: {signature_valid}\n")