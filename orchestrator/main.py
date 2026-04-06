from fastapi import FastAPI, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from google.cloud import storage
import httpx, asyncio, uuid, os

app = FastAPI(title="AI Clinical Orchestrator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

REPORT_AGENT_URL    = os.environ["REPORT_AGENT_URL"]
XRAY_AGENT_URL      = os.environ["XRAY_AGENT_URL"]
SCHEDULER_AGENT_URL = os.environ["SCHEDULER_AGENT_URL"]
TREATMENT_AGENT_URL = os.environ["TREATMENT_AGENT_URL"]
HISTORY_AGENT_URL   = os.environ["HISTORY_AGENT_URL"]
BUCKET_REPORTS      = "clinical-reports-store-492417"
BUCKET_XRAY         = "clinical-xray-store-492417"

storage_client = storage.Client()

async def call_agent(url, payload):
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(url, json=payload)
        r.raise_for_status()
        return r.json()

def upload_to_gcs(file_bytes, filename, bucket_name):
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(filename)
    blob.upload_from_string(file_bytes)
    return f"gs://{bucket_name}/{filename}"

@app.get("/")
async def root():
    return {"status": "AI Clinical Orchestrator running", "version": "1.0"}

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/upload-report")
async def upload_report(
    file: UploadFile = File(...),
    patient_id: str = Query(default="demo_patient")
):
    try:
        content = await file.read()
        filename = f"{uuid.uuid4()}_{file.filename}"
        gcs_uri = upload_to_gcs(content, filename, BUCKET_REPORTS)
        report_result = await call_agent(REPORT_AGENT_URL, {"gcs_uri": gcs_uri, "patient_id": patient_id})
        history_result = await call_agent(HISTORY_AGENT_URL, {"action": "get_reports", "patient_id": patient_id})
        treatment_result = await call_agent(TREATMENT_AGENT_URL, {
            "diagnosis": report_result.get("diagnosis", ""),
            "patient_history": history_result.get("reports", []),
            "age": 30
        })
        await call_agent(HISTORY_AGENT_URL, {
            "action": "save_report",
            "patient_id": patient_id,
            "type": "lab",
            "gcs_uri": gcs_uri,
            "diagnosis": report_result.get("diagnosis", ""),
            "summary": report_result.get("summary", ""),
            "abnormalities": report_result.get("abnormalities", []),
            "confidence": 0.9
        })
        return {
            "workflow": "report_analysis",
            "report_analysis": report_result,
            "treatment_recommendations": treatment_result,
            "message": f"Diagnosis: {report_result.get('diagnosis')}. Would you like to book an appointment?"
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/analyze-xray")
async def analyze_xray(
    file: UploadFile = File(...),
    patient_id: str = Query(default="demo_patient")
):
    try:
        content = await file.read()
        filename = f"{uuid.uuid4()}_{file.filename}"
        gcs_uri = upload_to_gcs(content, filename, BUCKET_XRAY)
        xray_task    = call_agent(XRAY_AGENT_URL, {"gcs_uri": gcs_uri, "patient_id": patient_id})
        history_task = call_agent(HISTORY_AGENT_URL, {"action": "get_reports", "patient_id": patient_id})
        xray_result, history_result = await asyncio.gather(xray_task, history_task)
        treatment_result = await call_agent(TREATMENT_AGENT_URL, {
            "diagnosis": xray_result.get("diagnosis", ""),
            "patient_history": history_result.get("reports", [])
        })
        await call_agent(HISTORY_AGENT_URL, {
            "action": "save_report",
            "patient_id": patient_id,
            "type": "xray",
            "gcs_uri": gcs_uri,
            "diagnosis": xray_result.get("diagnosis", ""),
            "summary": str(xray_result.get("findings", [])),
            "confidence": xray_result.get("confidence", 0.0)
        })
        diag = xray_result.get("diagnosis", "Unknown")
        conf = round(xray_result.get("confidence", 0) * 100, 1)
        return {
            "workflow": "xray_analysis",
            "xray_analysis": xray_result,
            "treatment_recommendations": treatment_result,
            "message": f"{diag} detected ({conf}% confidence). {xray_result.get('recommendation', '')}."
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/schedule")
async def schedule(
    patient_id: str = Query(...),
    doctor: str = Query(default="General Physician"),
    specialty: str = Query(default="General"),
    preferred_date: str = Query(default=None)
):
    try:
        result = await call_agent(SCHEDULER_AGENT_URL, {
            "patient_id": patient_id,
            "doctor": doctor,
            "specialty": specialty,
            "preferred_date": preferred_date
        })
        await call_agent(HISTORY_AGENT_URL, {
            "action": "save_appointment",
            "patient_id": patient_id,
            "doctor": doctor,
            "specialty": specialty,
            "date": result.get("scheduled_time", ""),
            "status": "confirmed"
        })
        return result
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.get("/get-history/{patient_id}")
async def get_history(patient_id: str):
    try:
        return await call_agent(HISTORY_AGENT_URL, {"action": "full_history", "patient_id": patient_id})
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/create-patient")
async def create_patient(name: str = Query(...), age: int = Query(...), email: str = Query(...), blood_group: str = Query(default="Unknown")):
    try:
        return await call_agent(HISTORY_AGENT_URL, {
            "action": "create_patient",
            "name": name,
            "age": age,
            "email": email,
            "blood_group": blood_group
        })
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})
