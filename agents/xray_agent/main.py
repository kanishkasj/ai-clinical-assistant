import functions_framework
import vertexai
from vertexai.generative_models import GenerativeModel, Part
import json

vertexai.init(project="ai-clinical-assistant-492417", location="us-central1")

@functions_framework.http
def xray_agent(request):
    if request.method == "OPTIONS":
        return ("", 204, {"Access-Control-Allow-Origin": "*"})
    headers = {"Access-Control-Allow-Origin": "*"}
    try:
        data = request.get_json(force=True)
        gcs_uri = data.get("gcs_uri", "")
        patient_id = data.get("patient_id", "")

        model = GenerativeModel("gemini-1.5-pro-vision")
        image_part = Part.from_uri(gcs_uri, mime_type="image/jpeg")
        prompt = """You are a radiology AI. Analyze this X-ray and return ONLY valid JSON (no markdown, no backticks):
{
  "diagnosis": "primary finding",
  "confidence": 0.85,
  "findings": ["finding1", "finding2"],
  "severity": "moderate",
  "affected_region": "description",
  "recommendation": "suggested action"
}"""
        result = model.generate_content([image_part, prompt])
        text = result.text.strip().replace("```json","").replace("```","")
        parsed = json.loads(text)
        return ({"status": "ok", "patient_id": patient_id, **parsed}, 200, headers)
    except Exception as e:
        return ({"error": str(e)}, 500, headers)
