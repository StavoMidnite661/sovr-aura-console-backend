"""
SOVR Empire AURA CONSOLE Backend
The central command & control backend for the SOVR financial ecosystem.
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import uvicorn

from core.config import settings
from core.guardian_ai import GuardianAI
from core.agent_kernel import AgentKernel
from core.system_state import SystemStateManager
from core.event_stream import EventStreamManager
from models.guardian_events import GuardianEvent, GuardianCommand
from services.voice_processor import VoiceProcessor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global instances
guardian_ai: Optional[GuardianAI] = None
agent_kernel: Optional[AgentKernel] = None
system_state: Optional[SystemStateManager] = None
event_stream: Optional[EventStreamManager] = None
voice_processor: Optional[VoiceProcessor] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    global guardian_ai, agent_kernel, system_state, event_stream, voice_processor
    
    logger.info("🚀 Initializing SOVR Empire AURA CONSOLE Backend...")
    
    # Initialize core systems
    system_state = SystemStateManager()
    event_stream = EventStreamManager()
    agent_kernel = AgentKernel(system_state, event_stream)
    guardian_ai = GuardianAI(agent_kernel, system_state, event_stream)
    voice_processor = VoiceProcessor(guardian_ai)
    
    # Initialize system state
    await system_state.initialize()
    
    # Start background tasks
    asyncio.create_task(guardian_ai.start_monitoring())
    asyncio.create_task(system_state.start_health_monitoring())
    
    logger.info("✅ AURA CONSOLE Backend initialized successfully")
    
    yield
    
    # Cleanup
    logger.info("🔄 Shutting down AURA CONSOLE Backend...")
    await guardian_ai.shutdown()
    await agent_kernel.shutdown()
    await system_state.cleanup()

# Create FastAPI app
app = FastAPI(
    title="SOVR Empire AURA CONSOLE Backend",
    description="Command & Control Backend for the SOVR Financial Ecosystem",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS for Vercel frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8000",
        "https://*.vercel.app",
        "https://your-console-domain.vercel.app",  # Replace with your actual domain
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Request/Response Models
class CommandRequest(BaseModel):
    command: str = Field(..., description="Guardian command to execute")
    args: Dict[str, Any] = Field(default_factory=dict, description="Command arguments")
    user_id: Optional[str] = Field(None, description="User ID for authentication")

class CommandResponse(BaseModel):
    success: bool
    message: str
    command_id: str

class SystemStatusResponse(BaseModel):
    status: str
    services: Dict[str, Any]
    metrics: Dict[str, Any]
    last_updated: datetime

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "service": "AURA CONSOLE Backend",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0"
    }

# System status endpoint
@app.get("/api/status", response_model=SystemStatusResponse)
async def get_system_status():
    """Get current system status and metrics"""
    if not system_state:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    status = await system_state.get_current_status()
    return SystemStatusResponse(**status)

# Server-Sent Events endpoint for real-time updates
@app.get("/api/events")
async def event_stream_endpoint(request: Request):
    """Server-Sent Events stream for real-time dashboard updates"""
    if not event_stream:
        raise HTTPException(status_code=503, detail="Event stream not initialized")
    
    async def generate_events():
        client_id = str(uuid.uuid4())
        logger.info(f"New SSE client connected: {client_id}")
        
        try:
            # Send initial connection event
            welcome_event = {
                "type": "connection_established",
                "payload": {
                    "client_id": client_id,
                    "timestamp": datetime.utcnow().isoformat(),
                    "message": "Connected to SOVR Empire Command & Control"
                }
            }
            yield f"data: {json.dumps(welcome_event)}\n\n"
            
            # Send full state sync
            if system_state:
                full_state = await system_state.get_full_state()
                sync_event = {
                    "type": "full_state_sync",
                    "payload": full_state
                }
                yield f"data: {json.dumps(sync_event)}\n\n"
            
            # Subscribe to event stream
            async for event in event_stream.subscribe(client_id):
                if await request.is_disconnected():
                    break
                yield f"data: {json.dumps(event.dict())}\n\n"
                
        except Exception as e:
            logger.error(f"SSE stream error for client {client_id}: {e}")
        finally:
            if event_stream:
                await event_stream.unsubscribe(client_id)
            logger.info(f"SSE client disconnected: {client_id}")
    
    return StreamingResponse(
        generate_events(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Cache-Control"
        }
    )

# Guardian command processing endpoint
@app.post("/api/command", response_model=CommandResponse)
async def process_command(command_request: CommandRequest):
    """Process Guardian AI commands"""
    if not guardian_ai:
        raise HTTPException(status_code=503, detail="Guardian AI not initialized")
    
    try:
        command_id = str(uuid.uuid4())
        logger.info(f"Processing command: {command_request.command} (ID: {command_id})")
        
        # Process command through Guardian AI
        result = await guardian_ai.process_command(
            command=command_request.command,
            args=command_request.args,
            command_id=command_id,
            user_id=command_request.user_id
        )
        
        return CommandResponse(
            success=result.get("success", True),
            message=result.get("message", "Command processed successfully"),
            command_id=command_id
        )
        
    except Exception as e:
        logger.error(f"Command processing error: {e}")
        raise HTTPException(status_code=500, detail=f"Command processing failed: {str(e)}")

# Agent management endpoints
@app.post("/api/agents/{agent_name}/activate")
async def activate_agent(agent_name: str, context: Optional[Dict[str, Any]] = None):
    """Activate a specific AI agent"""
    if not agent_kernel:
        raise HTTPException(status_code=503, detail="Agent kernel not initialized")
    
    try:
        result = await agent_kernel.activate_agent(agent_name, context or {})
        return {"success": True, "message": f"Agent {agent_name} activated", "agent_id": result["agent_id"]}
    except Exception as e:
        logger.error(f"Agent activation error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to activate agent: {str(e)}")

@app.post("/api/agents/{agent_name}/deactivate")
async def deactivate_agent(agent_name: str):
    """Deactivate a specific AI agent"""
    if not agent_kernel:
        raise HTTPException(status_code=503, detail="Agent kernel not initialized")
    
    try:
        await agent_kernel.deactivate_agent(agent_name)
        return {"success": True, "message": f"Agent {agent_name} deactivated"}
    except Exception as e:
        logger.error(f"Agent deactivation error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to deactivate agent: {str(e)}")

@app.get("/api/agents")
async def get_agent_status():
    """Get status of all AI agents"""
    if not agent_kernel:
        raise HTTPException(status_code=503, detail="Agent kernel not initialized")
    
    try:
        agents = await agent_kernel.get_agent_status()
        return {"agents": agents}
    except Exception as e:
        logger.error(f"Agent status error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get agent status: {str(e)}")

# WebSocket endpoint for voice communication
@app.websocket("/api/voice")
async def voice_websocket(websocket: WebSocket):
    """WebSocket endpoint for real-time voice communication with AURA"""
    await websocket.accept()
    client_id = str(uuid.uuid4())
    logger.info(f"Voice WebSocket client connected: {client_id}")
    
    try:
        if not voice_processor:
            await websocket.close(code=1011, reason="Voice processor not available")
            return
            
        # Register client with voice processor
        await voice_processor.register_client(client_id, websocket)
        
        async for message in websocket.iter_text():
            try:
                data = json.loads(message)
                await voice_processor.process_voice_data(client_id, data)
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "Invalid JSON format"
                }))
            except Exception as e:
                logger.error(f"Voice processing error: {e}")
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": f"Voice processing failed: {str(e)}"
                }))
                
    except WebSocketDisconnect:
        logger.info(f"Voice WebSocket client disconnected: {client_id}")
    except Exception as e:
        logger.error(f"Voice WebSocket error: {e}")
    finally:
        if voice_processor:
            await voice_processor.unregister_client(client_id)

# Diagnostic endpoints
@app.get("/api/diagnostics/network")
async def network_diagnostics():
    """Run network diagnostic tests"""
    if not system_state:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        diagnostics = await system_state.run_network_diagnostics()
        return {"diagnostics": diagnostics}
    except Exception as e:
        logger.error(f"Network diagnostics error: {e}")
        raise HTTPException(status_code=500, detail=f"Diagnostics failed: {str(e)}")

@app.get("/api/diagnostics/security")
async def security_diagnostics():
    """Run security diagnostic tests"""
    if not system_state:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        diagnostics = await system_state.run_security_diagnostics()
        return {"diagnostics": diagnostics}
    except Exception as e:
        logger.error(f"Security diagnostics error: {e}")
        raise HTTPException(status_code=500, detail=f"Security diagnostics failed: {str(e)}")

# Compliance monitoring
@app.get("/api/compliance")
async def get_compliance_status():
    """Get current compliance status"""
    if not system_state:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        compliance = await system_state.get_compliance_status()
        return {"compliance": compliance}
    except Exception as e:
        logger.error(f"Compliance status error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get compliance status: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
