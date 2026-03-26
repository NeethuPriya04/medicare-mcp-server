from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import json
import uvicorn

app = FastAPI()

TOOLS = [
    {
        "name": "check_drug_interactions",
        "description": "Check for dangerous drug interactions between a senior patient's medications",
        "inputSchema": {
            "type": "object",
            "properties": {
                "medications": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of medication names to check"
                }
            },
            "required": ["medications"]
        }
    },
    {
        "name": "get_patient_summary",
        "description": "Get a synthetic FHIR-compatible medication summary for a senior patient",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "send_caregiver_alert",
        "description": "Send an alert to caregiver when a senior misses their medication",
        "inputSchema": {
            "type": "object",
            "properties": {
                "patient_name": {"type": "string"},
                "medication": {"type": "string"},
                "minutes_overdue": {"type": "number"}
            },
            "required": ["patient_name", "medication", "minutes_overdue"]
        }
    }
]

@app.get("/mcp")
async def mcp_info():
    return {"name": "medicare-connect-mcp", "version": "1.0.0", "tools": TOOLS}

@app.post("/mcp")
async def mcp_handler(request: Request):
    try:
        body = await request.json()
    except:
        return JSONResponse(status_code=400, content={"error": "Invalid JSON"})
    
    method = body.get("method")
    params = body.get("params", {})
    request_id = body.get("id")

    def make_response(result):
        return {"jsonrpc": "2.0", "id": request_id, "result": result}

    if method == "initialize":
        return make_response({
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "medicare-connect-mcp", "version": "1.0.0"}
        })

    elif method == "notifications/initialized":
        return {}

    elif method == "tools/list":
        return make_response({"tools": TOOLS})

    elif method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments", {})

        if name == "check_drug_interactions":
            medications = arguments.get("medications", [])
            interactions = {
                ("amlodipine", "atorvastatin"): "⚠️ Mild interaction: May increase statin levels. Monitor for muscle pain.",
                ("metformin", "ibuprofen"): "⚠️ Caution: NSAIDs may reduce metformin effectiveness.",
                ("warfarin", "aspirin"): "🚨 HIGH RISK: Increased bleeding risk. Consult doctor immediately.",
            }
            found = []
            meds_lower = [m.lower() for m in medications]
            for (a, b), msg in interactions.items():
                if a in meds_lower and b in meds_lower:
                    found.append(msg)
            result = found if found else ["✅ No known interactions found."]
            return make_response({"content": [{"type": "text", "text": "\n".join(result)}]})

        elif name == "get_patient_summary":
            return make_response({"content": [{"type": "text", "text": json.dumps({
                "resourceType": "Bundle",
                "patient": "John Doe (Synthetic)",
                "age": 72,
                "medications": [
                    {"name": "Amlodipine", "dose": "10mg", "time": "8:00 AM", "status": "Taken"},
                    {"name": "Metformin", "dose": "500mg", "time": "2:00 PM", "status": "Missed"},
                    {"name": "Atorvastatin", "dose": "20mg", "time": "6:00 PM", "status": "Upcoming"}
                ],
                "adherence_today": "67%",
                "alert": "Metformin missed - 45 mins overdue"
            }, indent=2)}]})

        elif name == "send_caregiver_alert":
            patient = arguments.get("patient_name", "Patient")
            medication = arguments.get("medication", "medication")
            minutes = arguments.get("minutes_overdue", 0)
            return make_response({"content": [{"type": "text", "text": f"🚨 ALERT SENT: {patient} missed {medication} — {minutes} minutes overdue. Caregiver notified via MediCare Connect."}]})

        return make_response({"content": [{"type": "text", "text": "Tool not found"}]})

    return JSONResponse(status_code=200, content={"jsonrpc": "2.0", "id": request_id, "result": {}})

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)