use actix_web::{web, App, HttpResponse, HttpServer};
use base64::{engine::general_purpose::STANDARD as BASE64, Engine};
use chrono::Utc;
use std::sync::Mutex;
mod database;
mod document_builder;
mod models;
use database::Database;
use models::*;

const IVID_BASE_URL: &str = "http://localhost:4000";
const TAXPAYER_CODE: &str = "LV-TAX-123456";
const LOCATION_UID: &str = "LOC-001";

async fn initialize(data: web::Data<Mutex<Database>>) -> HttpResponse {
    {
        let db = data.lock().unwrap();
        if db.is_initialized() {
            let (cash_register_no, fiscal_data_server) = db.get_registration();
            return HttpResponse::Ok().json(InitializeResponse { cash_register_no, fiscal_data_server });
        }
    }

    let reg_req = IVidRegisterRequest {
        taxpayer_code: TAXPAYER_CODE.to_string(),
        software_company_name: "PrototypeCo".to_string(),
        software_name: "FiscalPrototype".to_string(),
        software_version: "1.0".to_string(),
        location_uid: LOCATION_UID.to_string(),
    };
    let ivid_url = IVID_BASE_URL.to_string();

    let ivid_resp = web::block(move || {
        reqwest::blocking::Client::new()
            .post(format!("{ivid_url}/register"))
            .json(&reg_req)
            .send()
            .unwrap()
            .json::<IVidRegisterResponse>()
            .unwrap()
    })
    .await
    .unwrap();

    {
        let db = data.lock().unwrap();
        db.save_registration(&ivid_resp.cash_register_no, &ivid_resp.fiscal_data_server_url);
    }

    HttpResponse::Ok().json(InitializeResponse {
        cash_register_no: ivid_resp.cash_register_no,
        fiscal_data_server: ivid_resp.fiscal_data_server_url,
    })
}

async fn submit_document(
    data: web::Data<Mutex<Database>>,
    req: web::Json<SubmitDocumentRequest>,
) -> HttpResponse {
    let req = req.into_inner();

    if !data.lock().unwrap().is_initialized() {
        return HttpResponse::BadRequest().body("FP is not initialized.");
    }

    let cash_register_no;
    let document_number;
    let fiscal_day_number;
    let receipt_in_day: i64;
    let document_datetime;
    let document_hash;
    let previous_document_hash;

    {
        let db = data.lock().unwrap();

        let (cr_no, _) = db.get_registration();
        cash_register_no = cr_no;

        document_number = db.next_document_number();

        if req.document_type == "fiscalDay" {
            fiscal_day_number = db.next_fiscal_day_number();
            receipt_in_day = 0;
        } else {
            fiscal_day_number = db.get_last_fiscal_day_number();
            receipt_in_day = db.next_receipt_in_day();
        }

        document_datetime = req
            .document_datetime
            .clone()
            .unwrap_or_else(|| Utc::now().to_rfc3339());

        let body = document_builder::build_body(
            document_number,
            &document_datetime,
            &req.document_type,
            TAXPAYER_CODE,
            &cash_register_no,
            LOCATION_UID,
            &req,
        );
        document_hash = document_builder::compute_document_hash(&body);

        previous_document_hash = db
            .get_last_hash(&req.document_type)
            .unwrap_or_else(|| document_hash.clone());
    }

    let xml = document_builder::build_package_document(
        TAXPAYER_CODE,
        &cash_register_no,
        document_number,
        &document_datetime,
        fiscal_day_number,
        receipt_in_day,
        &req.document_type,
        &document_hash,
        &previous_document_hash,
        LOCATION_UID,
        &req,
    );

    let submit_req = IVidSubmitRequest {
        package_document: BASE64.encode(xml.as_bytes()),
        request_number: format!("{cash_register_no}-{document_number}"),
        request_datetime: Utc::now().to_rfc3339(),
    };
    let ivid_url = IVID_BASE_URL.to_string();

    let ivid_resp = web::block(move || {
        reqwest::blocking::Client::new()
            .post(format!("{ivid_url}/document"))
            .json(&submit_req)
            .send()
            .unwrap()
            .json::<serde_json::Value>()
            .unwrap()
    })
    .await
    .unwrap();

    if ivid_resp["operation_status"].as_str() != Some("SUCCESS") {
        let msg = ivid_resp["message"].as_str().unwrap_or("i.VID error");
        return HttpResponse::BadRequest().body(msg.to_string());
    }

    data.lock().unwrap().save_hash(&req.document_type, &document_hash);

    let doc_info: DocumentInfo =
        serde_json::from_value(ivid_resp["document_info"].clone()).unwrap();
    HttpResponse::Ok().json(doc_info)
}

async fn get_status(data: web::Data<Mutex<Database>>) -> HttpResponse {
    HttpResponse::Ok().json(data.lock().unwrap().get_status())
}

#[actix_web::main]
async fn main() -> std::io::Result<()> {
    let db = Database::new("fp_rust/fp.db");
    let db_data = web::Data::new(Mutex::new(db));

    HttpServer::new(move || {
        App::new()
            .app_data(db_data.clone())
            .route("/admin/initialize", web::post().to(initialize))
            .route("/documents", web::post().to(submit_document))
            .route("/status", web::get().to(get_status))
    })
    .bind("0.0.0.0:3001")?
    .run()
    .await
}
