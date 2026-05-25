from typing import Optional

cash_registers: dict = {}
hash_chain: dict = {}


def register(cash_register_no: str, taxpayer_code: str,
             fiscal_data_server_url: str, location_uid: str) -> None:
    cash_registers[cash_register_no] = {
        "taxpayer_code": taxpayer_code,
        "fiscal_data_server_url": fiscal_data_server_url,
        "location_uid": location_uid,
    }


def get_register(cash_register_no: str) -> Optional[dict]:
    return cash_registers.get(cash_register_no)


def get_last_hash(cash_register_no: str, document_type: str) -> Optional[str]:
    return hash_chain.get((cash_register_no, document_type))


def update_last_hash(cash_register_no: str, document_type: str,
                     document_hash: str) -> None:
    hash_chain[(cash_register_no, document_type)] = document_hash
