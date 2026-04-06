import functions_framework
from google.cloud import vision
import vertexai
from vertexai.generative_models import GenerativeModel
import json

vertexai.init(project="ai-clinical-assistant-492417", location="us-central1")

@functions_framework.http
def report_agent(request):
    if request.method == "OPTIONS":
        return ("", 204, {"Access-Control-Allow-Origin": "*"})
    headers = {"Access-Control-Allow-Origin": "*"}
    try:
        data = request.get_json(force=True)
        gcs_uri = data.get("gcs_uri", "")
        patient_id = data.get("patient_id", "")

        # Step 1: OCR
        client = vision.ImageAnnotatorClient()
        image = vision.Image(source=vision.ImageSource(image_uri=gcs_uri))
        response = client.document_text_detection(image=image)
        extracted_text = response.full_text_annotation.text

        # Step 2: Gemini analysis
        model = GenerativeModel("gemini-1.5-pro")
        prompt = f"""You are a medical assistant. Analyze this medical report and return ONLY valid JSON (no markdown, no backticks):
{{
  "summary": "2-3 sentence summary",
  "diagnosis": "primary diagnosis",
  "abnormalities": ["finding1", "finding2"],
  "severity": "low",
  "recommendations": "next steps"
}}
Report text:
{extracted_text[:4000]}"""
        result = model.generate_content(prompt)
        text = result.text.strip().replace("```json","").replace("```","")
        parsed = json.loads(text)
        return ({"status": "ok", "patient_id": patient_id, **parsed}, 200, headers)
    except Exception as e:
        return ({"error": str(e)}, 500, headers)
