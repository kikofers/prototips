use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
pub struct InitializeResponse {
    pub cash_register_no: String,
    pub fiscal_data_server: String,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct SubmitDocumentRequest {
    pub document_type: String,
    #[serde(default)]
    pub document_datetime: Option<String>,
    #[serde(default)]
    pub total_sales_amount: Option<f64>,
    #[serde(default)]
    pub total_sales_tax_amount: Option<f64>,
    #[serde(default)]
    pub tax_rate: Option<String>,
    #[serde(default)]
    pub tax_amount: Option<f64>,
    #[serde(default)]
    pub sales_amount_after_tax: Option<f64>,
    #[serde(default)]
    pub total_amount_to_pay: Option<f64>,
    #[serde(default)]
    pub payment_type: Option<String>,
    #[serde(default)]
    pub paid_amount: Option<f64>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct DocumentInfo {
    pub document_number: i64,
    pub document_info_block: String,
    pub document_signature: String,
    pub signature_datetime: String,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct StatusResponse {
    pub initialized: bool,
    pub cash_register_no: Option<String>,
    pub fiscal_data_server: Option<String>,
    pub last_document_number: i64,
    pub last_fiscal_day_number: i64,
    pub last_receipt_in_day: i64,
    pub last_hash_fiscal_day: Option<String>,
    pub last_hash_fiscal_receipt: Option<String>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct IVidRegisterRequest {
    pub taxpayer_code: String,
    pub software_company_name: String,
    pub software_name: String,
    pub software_version: String,
    pub location_uid: String,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct IVidRegisterResponse {
    pub cash_register_no: String,
    pub fiscal_data_server_url: String,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct IVidSubmitRequest {
    pub package_document: String,
    pub request_number: String,
    pub request_datetime: String,
}
