import functions_framework
import vertexai
from vertexai.generative_models import GenerativeModel
import json

vertexai.init(project="ai-clinical-assistant-492417", location="us-central1")

@functions_framework.http
def treatment_agent(request):
    if request.method == "OPTIONS":
        return ("", 204, {"Access-Control-Allow-Origin": "*"})
    headers = {"Access-Control-Allow-Origin": "*"}
    try:
        data = request.get_json(force=True)
        diagnosis = data.get("diagnosis", "")
        history = json.dumps(data.get("patient_history", [])[-3:])
        age = data.get("age", "unknown")

        model = GenerativeModel("gemini-1.5-pro")
        prompt = f"""You are a clinical decision support AI. Return ONLY valid JSON (no markdown, no backticks):
{{
  "treatment_plan": ["step1", "step2"],
  "medications": [{{"name": "med", "dosage": "dose", "duration": "duration"}}],
  "dietary_advice": ["advice1"],
  "lifestyle_changes": ["change1"],
  "follow_up_in": "2 weeks",
  "urgency": "routine",
  "disclaimer": "Consult a licensed physician before following these recommendations."
}}
Diagnosis: {diagnosis}
Patient age: {age}
Past history: {history}"""
        result = model.generate_content(prompt)
        text = result.text.strip().replace("```json","").replace("```","")
        parsed = json.loads(text)
        return ({"status": "ok", **parsed}, 200, headers)
    except Exception as e:
        return ({"error": str(e)}, 500, headers)
