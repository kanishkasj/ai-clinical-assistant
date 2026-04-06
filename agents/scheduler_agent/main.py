import functions_framework
from datetime import datetime, timedelta, timezone
import uuid

@functions_framework.http
def scheduler_agent(request):
    if request.method == "OPTIONS":
        return ("", 204, {"Access-Control-Allow-Origin": "*"})
    headers = {"Access-Control-Allow-Origin": "*"}
    try:
        data = request.get_json(force=True)
        doctor = data.get("doctor", "General Physician")
        specialty = data.get("specialty", "General")
        preferred_date = data.get("preferred_date")

        if preferred_date:
            start_dt = datetime.fromisoformat(preferred_date)
        else:
            start_dt = datetime.now(timezone.utc) + timedelta(days=1)
            start_dt = start_dt.replace(hour=10, minute=0, second=0, microsecond=0)

        appt_id = str(uuid.uuid4())
        return ({
            "status": "booked",
            "appt_id": appt_id,
            "doctor": doctor,
            "specialty": specialty,
            "scheduled_time": start_dt.isoformat(),
            "message": f"Appointment booked with {doctor} ({specialty}) on {start_dt.strftime('%Y-%m-%d at %H:%M UTC')}"
        }, 200, headers)
    except Exception as e:
        return ({"error": str(e)}, 500, headers)
