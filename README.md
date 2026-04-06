# AI Clinical Assistant

Multi-agent healthcare workflow system built on Google Cloud for Gen AI Academy APAC Hackathon.

## Live Demo
Frontend: https://storage.googleapis.com/clinical-frontend-492417/index.html

## Architecture
- **Orchestrator**: Cloud Run (FastAPI)
- **5 Sub-agents**: Cloud Functions gen2
- **Database**: Firestore
- **AI**: Vertex AI Gemini 1.5 Pro + Vision
- **Storage**: Cloud Storage
- **MCP Tool**: Google Calendar API

## Agents
| Agent | Role |
|---|---|
| report_agent | OCR + Gemini lab report analysis |
| xray_agent | Gemini Vision X-ray diagnosis |
| treatment_agent | AI treatment recommendations |
| scheduler_agent | Google Calendar appointment booking |
| history_agent | Firestore patient data management |

## Setup
See deployment guide in docs/deployment.md

## Project
Google Cloud Project: ai-clinical-assistant-492417
Region: us-central1
