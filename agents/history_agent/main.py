import functions_framework
from google.cloud import firestore
from datetime import datetime, timezone
import uuid

db = firestore.Client()

def _serialize(doc_id, data):
    out = {"id": doc_id}
    for k, v in data.items():
        if hasattr(v, "isoformat"):
            out[k] = v.isoformat()
        else:
            out[k] = v
    return out

def _require(data, field):
    val = data.get(field)
    if val is None or val == "":
        raise ValueError(f"Missing required field: '{field}'")
    return val

@functions_framework.http
def history_agent(request):
    if request.method == "OPTIONS":
        return ("", 204, {"Access-Control-Allow-Origin": "*"})
    headers = {"Access-Control-Allow-Origin": "*"}
    try:
        data = request.get_json(force=True)
        action = data.get("action", "")

        if action == "get_reports":
            patient_id = _require(data, "patient_id")
            docs = db.collection("reports").where("patient_id", "==", patient_id).order_by("created_at", direction=firestore.Query.DESCENDING).limit(10).stream()
            reports = [_serialize(d.id, d.to_dict()) for d in docs]
            return ({"status": "ok", "reports": reports, "count": len(reports)}, 200, headers)

        elif action == "save_report":
            patient_id = _require(data, "patient_id")
            rid = str(uuid.uuid4())
            now = datetime.now(timezone.utc)
            db.collection("reports").document(rid).set({
                "patient_id": patient_id,
                "type": data.get("type", "lab"),
                "diagnosis": data.get("diagnosis", ""),
                "gcs_uri": data.get("gcs_uri", ""),
                "summary": data.get("summary", ""),
                "abnormalities": data.get("abnormalities", []),
                "confidence": float(data.get("confidence", 0.0)),
                "severity": data.get("severity", "unknown"),
                "created_at": now,
                "updated_at": now,
            })
            return ({"status": "saved", "report_id": rid}, 200, headers)

        elif action == "create_patient":
            pid = str(uuid.uuid4())
            now = datetime.now(timezone.utc)
            db.collection("patients").document(pid).set({
                "name": _require(data, "name"),
                "age": int(_require(data, "age")),
                "email": _require(data, "email"),
                "phone": data.get("phone", ""),
                "blood_group": data.get("blood_group", "unknown"),
                "allergies": data.get("allergies", []),
                "existing_conditions": data.get("existing_conditions", []),
                "created_at": now,
            })
            return ({"status": "created", "patient_id": pid}, 200, headers)

        elif action == "update_patient":
            patient_id = _require(data, "patient_id")
            ref = db.collection("patients").document(patient_id)
            excluded = {"action", "patient_id"}
            updates = {k: v for k, v in data.items() if k not in excluded}
            updates["updated_at"] = datetime.now(timezone.utc)
            ref.set(updates, merge=True)
            return ({"status": "updated", "patient_id": patient_id}, 200, headers)

        elif action == "full_history":
            patient_id = _require(data, "patient_id")
            pdoc = db.collection("patients").document(patient_id).get()
            patient = _serialize(pdoc.id, pdoc.to_dict()) if pdoc.exists else {}
            rdocs = db.collection("reports").where("patient_id", "==", patient_id).order_by("created_at", direction=firestore.Query.DESCENDING).limit(10).stream()
            reports = [_serialize(d.id, d.to_dict()) for d in rdocs]
            adocs = db.collection("appointments").where("patient_id", "==", patient_id).limit(10).stream()
            appointments = [_serialize(d.id, d.to_dict()) for d in adocs]
            appointments = [a for a in appointments if a.get("status") != "cancelled"]
            return ({
                "status": "ok",
                "patient": patient,
                "reports": reports,
                "appointments": appointments,
                "report_count": len(reports),
                "appt_count": len(appointments)
            }, 200, headers)

        elif action == "save_appointment":
            patient_id = _require(data, "patient_id")
            aid = str(uuid.uuid4())
            now = datetime.now(timezone.utc)
            db.collection("appointments").document(aid).set({
                "patient_id": patient_id,
                "doctor": data.get("doctor", ""),
                "specialty": data.get("specialty", "General"),
                "date": data.get("date", ""),
                "status": data.get("status", "pending"),
                "google_event_id": data.get("google_event_id", ""),
                "created_at": now,
            })
            return ({"status": "saved", "appt_id": aid}, 200, headers)

        else:
            return ({"error": f"Unknown action: {action}"}, 400, headers)

    except ValueError as e:
        return ({"error": str(e)}, 400, headers)
    except Exception as e:
        return ({"error": "Internal error", "detail": str(e)}, 500, headers)
