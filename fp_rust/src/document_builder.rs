use base64::{engine::general_purpose::STANDARD as BASE64, Engine};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;
use crate::models::SubmitDocumentRequest;

pub fn build_body(
    document_number: i64,
    document_datetime: &str,
    document_type: &str,
    registration_number: &str,
    cash_register_no: &str,
    location_uid: &str,
    req: &SubmitDocumentRequest,
) -> BTreeMap<String, Value> {
    let is_receipt = document_type == "fiscalReceipt";

    let opt_f = |v: Option<f64>| -> Value {
        if is_receipt { v.map_or(Value::Null, |n| json!(n)) } else { Value::Null }
    };
    let opt_s = |v: Option<&String>| -> Value {
        if is_receipt { v.map_or(Value::Null, |s| json!(s)) } else { Value::Null }
    };

    let mut body = BTreeMap::new();
    body.insert("cash_register_no".into(),        json!(cash_register_no));
    body.insert("document_datetime".into(),       json!(document_datetime));
    body.insert("document_number".into(),         json!(document_number));
    body.insert("document_type".into(),           json!(document_type));
    body.insert("location_uid".into(),            json!(location_uid));
    body.insert("paid_amount".into(),             opt_f(req.paid_amount));
    body.insert("payment_type".into(),            opt_s(req.payment_type.as_ref()));
    body.insert("registration_number".into(),     json!(registration_number));
    body.insert("sales_amount_after_tax".into(),  opt_f(req.sales_amount_after_tax));
    body.insert("tax_amount".into(),              opt_f(req.tax_amount));
    body.insert("tax_rate".into(),                opt_s(req.tax_rate.as_ref()));
    body.insert("total_amount_to_pay".into(),     opt_f(req.total_amount_to_pay));
    body.insert("total_sales_amount".into(),      opt_f(req.total_sales_amount));
    body.insert("total_sales_tax_amount".into(),  opt_f(req.total_sales_tax_amount));
    body
}

pub fn compute_document_hash(body: &BTreeMap<String, Value>) -> String {
    let json_str = serde_json::to_string(body).unwrap();
    let digest = Sha256::digest(json_str.as_bytes());
    BASE64.encode(digest)
}

pub fn build_package_document(
    registration_number: &str,
    cash_register_no: &str,
    document_number: i64,
    document_datetime: &str,
    fiscal_day_number: i64,
    receipt_in_day: i64,
    document_type: &str,
    document_hash: &str,
    previous_document_hash: &str,
    location_uid: &str,
    req: &SubmitDocumentRequest,
) -> String {
    let receipt_number_xml = if document_type == "fiscalReceipt" && receipt_in_day > 0 {
        format!("\n        <receiptNumberInFiscalDay>{receipt_in_day}</receiptNumberInFiscalDay>")
    } else {
        String::new()
    };

    let body_xml = if document_type == "fiscalReceipt" {
        let tsa  = req.total_sales_amount.unwrap_or(0.0);
        let tsta = req.total_sales_tax_amount.unwrap_or(0.0);
        let tr   = req.tax_rate.as_deref().unwrap_or("");
        let ta   = req.tax_amount.unwrap_or(0.0);
        let saat = req.sales_amount_after_tax.unwrap_or(0.0);
        let tatp = req.total_amount_to_pay.unwrap_or(0.0);
        let pt   = req.payment_type.as_deref().unwrap_or("");
        let pa   = req.paid_amount.unwrap_or(0.0);
        format!(
            r#"<receipt>
      <documentFiscalAmounts>
        <salesOperationData>
          <totalSalesAmount>{tsa}</totalSalesAmount>
          <totalSalesTaxAmount>{tsta}</totalSalesTaxAmount>
          <salesOperationTaxDetails>
            <salesOperationTaxLine>
              <taxRate>{tr}</taxRate>
              <taxAmount>{ta}</taxAmount>
              <salesAmountAfterTax>{saat}</salesAmountAfterTax>
            </salesOperationTaxLine>
          </salesOperationTaxDetails>
        </salesOperationData>
      </documentFiscalAmounts>
      <receiptPayments>
        <totalAmountToPay>{tatp}</totalAmountToPay>
        <paymentDetails>
          <paymentDetail>
            <paymentType>{pt}</paymentType>
            <paidAmountNatCur>{pa}</paidAmountNatCur>
          </paymentDetail>
        </paymentDetails>
      </receiptPayments>
    </receipt>"#
        )
    } else {
        "<fiscalDay/>".to_string()
    };

    format!(
        r#"<?xml version="1.0" encoding="utf-8"?>
<packageDocument xmlns="http://vf.ieka.vmi.lt/payload" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <packageHeader>
    <registrationNumber>{registration_number}</registrationNumber>
    <cashRegisterRegistrationNo>{cash_register_no}</cashRegisterRegistrationNo>
    <softwareCompanyName>PrototypeCo</softwareCompanyName>
    <softwareName>FiscalPrototype</softwareName>
    <softwareVersion>1.0</softwareVersion>
    <fileVersion>i.EKA VF 1.2.</fileVersion>
  </packageHeader>
  <document>
    <documentHeader>
      <documentDateTime>{document_datetime}</documentDateTime>
      <documentNumber>{document_number}</documentNumber>
      <specificDocumentTypeNumber>
        <fiscalDayNumber>{fiscal_day_number}</fiscalDayNumber>{receipt_number_xml}
      </specificDocumentTypeNumber>
      <documentHash>{document_hash}</documentHash>
      <previousDocumentHash>{previous_document_hash}</previousDocumentHash>
      <location>
        <locationUID>{location_uid}</locationUID>
      </location>
    </documentHeader>
    {body_xml}
  </document>
</packageDocument>"#
    )
}
