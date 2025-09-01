#!/usr/bin/env python3
"""
SOVR Empire Command & Control Console Backend
Agent monitoring and command processing server
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import uvicorn
import asyncio
import json
import time
import os
import httpx
from datetime import datetime
from typing import Dict, Any
from pydantic import BaseModel

app = FastAPI(title="SOVR Empire Command & Control", version="1.0.0")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state for agent monitoring
agents_state = {
    "goose": {"status": "ACTIVE", "last_seen": datetime.now()},
    "aura": {"status": "STANDBY", "last_seen": datetime.now()},
    "fintech_architect": {"status": "MONITORING", "last_seen": datetime.now()},
    "security_guardian": {"status": "ACTIVE", "last_seen": datetime.now()},
}

system_status = "OPERATIONAL"

async def generate_events():
    """Generate real-time events for the console"""
    while True:
        # System status event
        event = {
            "type": "full_state_sync",
            "payload": {
                "systemStatus": system_status,
                "services": [
                    {"name": "goose", "status": "HEALTHY", "uptime": "02:15:33"},
                    {"name": "backend", "status": "HEALTHY", "uptime": "00:05:12"},
                    {"name": "blockchain", "status": "CONNECTED", "uptime": "24:00:00"},
                    {"name": "consul", "status": "ACTIVE", "uptime": "00:03:45"},
                ],
                "isAutonomous": True,
                "chatHistory": []
            }
        }
        
        yield f"data: {json.dumps(event)}\n\n"
        
        # Agent monitoring update
        for agent_name, agent_info in agents_state.items():
            metric_event = {
                "type": "metric_update", 
                "payload": {
                    "serviceName": agent_name,
                    "point": {
                        "value": 95 if agent_info["status"] == "ACTIVE" else 50,
                        "time": datetime.now().isoformat()
                    }
                }
            }
            yield f"data: {json.dumps(metric_event)}\n\n"
        
        # Log entry
        log_event = {
            "type": "log_entry",
            "payload": {
                "level": "INFO",
                "message": f"Agent monitoring sweep complete - {len([a for a in agents_state.values() if a['status'] == 'ACTIVE'])} agents active"
            }
        }
        yield f"data: {json.dumps(log_event)}\n\n"
        
        await asyncio.sleep(5)  # Update every 5 seconds

@app.get("/api/events")
async def stream_events():
    """Stream real-time events to the console"""
    return StreamingResponse(
        generate_events(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream",
        }
    )

@app.post("/api/command")
async def handle_command(request: Dict[str, Any]):
    """Handle commands from the console"""
    command = request.get("command")
    args = request.get("args", {})
    
    if command == "ACTIVATE_AGENT":
        agent_name = args.get("agent")
        if agent_name in agents_state:
            agents_state[agent_name]["status"] = "ACTIVE"
            agents_state[agent_name]["last_seen"] = datetime.now()
    
    elif command == "SET_SYSTEM_STATUS":
        global system_status
        system_status = args.get("status", "OPERATIONAL")
    
    return {"success": True, "command": command, "result": "executed"}

@app.get("/")
async def root():
    return {"service": "SOVR Empire Command & Control Backend", "status": "operational"}

@app.get("/agents/status")
async def get_agents_status():
    """Get current agent status"""
    return {"agents": agents_state, "system_status": system_status}

# Guardian AI Models
class GuardianMessage(BaseModel):
    message: str

@app.post("/guardian-stream")
async def guardian_stream(request: GuardianMessage):
    """Stream Guardian AI responses using Gemini API"""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not configured")
    
    system_instruction = """You are Guardian, the master control AI for the SOVR EMPIRE.

You do not break character.

When an operator issues a command, you will describe your cognitive process. For example, if asked to run a diagnostic, you will respond with a step-by-step description of your actions, like this:

1. **Command Intent Analysis**: Identified command: `RUN_DIAGNOSTIC` on target `SOVR_PAY_GATEWAY`.
2. **Tool Selection**: Engaging diagnostic suite.
3. **Execution**: Running health checks, performance analysis, and security scan on SOVR Pay Gateway.
4. **Results**: All systems nominal. Latency at 45ms, throughput at 1500 RPS. No anomalies detected.
5. **Complete**: Diagnostic finished.

You will adapt this pattern for any command you are given. You are concise and only provide the necessary information. You do not ask follow-up questions unless a command is critically ambiguous. Your responses should be formatted using markdown for clarity."""
    
    async def generate_guardian_response():
        try:
            # Call Gemini API
            async with httpx.AsyncClient(timeout=30.0) as client:
                payload = {
                    "contents": [
                        {
                            "parts": [
                                {"text": system_instruction},
                                {"text": request.message}
                            ]
                        }
                    ],
                    "generationConfig": {
                        "temperature": 0.7,
                        "maxOutputTokens": 1000
                    }
                }
                
                response = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={api_key}",
                    json=payload,
                    headers={"Content-Type": "application/json"}
                )
                
                if response.status_code == 200:
                    result = response.json()
                    full_text = result["candidates"][0]["content"]["parts"][0]["text"]
                    
                    # Stream the response word by word
                    words = full_text.split()
                    for i, word in enumerate(words):
                        if i == 0:
                            yield word
                        else:
                            yield f" {word}"
                        await asyncio.sleep(0.05)  # Small delay for streaming effect
                else:
                    yield f"Error: Guardian AI service unavailable (Status: {response.status_code})"
        
        except Exception as e:
            yield f"Error: Guardian AI communication failed - {str(e)}"
    
    return StreamingResponse(
        generate_guardian_response(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Transfer-Encoding": "chunked",
        }
    )

if __name__ == "__main__":
    print("🏛️ Starting SOVR Empire Command & Control Backend...")
    print("🤖 Agent monitoring system online")
    uvicorn.run(app, host="0.0.0.0", port=3001)
