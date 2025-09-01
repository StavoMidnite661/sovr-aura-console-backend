"""
Voice Processor Service
Real-time voice communication system for AURA Console
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime
from typing import Dict, Optional, Any
from fastapi import WebSocket

from models.guardian_events import GuardianEvent, EventType, VoiceDataPayload
from core.config import settings

logger = logging.getLogger(__name__)

class VoiceProcessor:
    """Handles real-time voice communication with AURA"""
    
    def __init__(self, guardian_ai):
        self.guardian_ai = guardian_ai
        self.active_clients: Dict[str, WebSocket] = {}
        self.client_sessions: Dict[str, Dict] = {}
        self.audio_buffer: Dict[str, bytes] = {}
        self._processing = False
        
    async def register_client(self, client_id: str, websocket: WebSocket):
        """Register a new voice client"""
        self.active_clients[client_id] = websocket
        self.client_sessions[client_id] = {
            "connected_at": datetime.utcnow(),
            "audio_chunks_received": 0,
            "transcriptions_sent": 0,
            "synthesis_responses": 0,
            "session_active": True
        }
        self.audio_buffer[client_id] = b""
        
        logger.info(f"Voice client registered: {client_id}")
        
        # Send welcome message
        await self._send_to_client(client_id, {
            "type": "connection_established",
            "message": "🎤 Voice connection established with AURA",
            "client_id": client_id,
            "capabilities": ["speech_recognition", "voice_synthesis", "real_time_processing"]
        })
    
    async def unregister_client(self, client_id: str):
        """Unregister a voice client"""
        if client_id in self.active_clients:
            del self.active_clients[client_id]
        if client_id in self.client_sessions:
            del self.client_sessions[client_id]
        if client_id in self.audio_buffer:
            del self.audio_buffer[client_id]
        
        logger.info(f"Voice client unregistered: {client_id}")
    
    async def process_voice_data(self, client_id: str, data: Dict[str, Any]):
        """Process incoming voice data from client"""
        if client_id not in self.active_clients:
            logger.warning(f"Received data from unregistered client: {client_id}")
            return
        
        try:
            data_type = data.get("type")
            
            if data_type == "audio_chunk":
                await self._handle_audio_chunk(client_id, data)
            elif data_type == "voice_command":
                await self._handle_voice_command(client_id, data)
            elif data_type == "transcription":
                await self._handle_transcription(client_id, data)
            elif data_type == "start_recording":
                await self._handle_start_recording(client_id)
            elif data_type == "stop_recording":
                await self._handle_stop_recording(client_id)
            else:
                await self._send_error(client_id, f"Unknown data type: {data_type}")
        
        except Exception as e:
            logger.error(f"Voice data processing error for client {client_id}: {e}")
            await self._send_error(client_id, f"Processing error: {str(e)}")
    
    async def _handle_audio_chunk(self, client_id: str, data: Dict[str, Any]):
        """Handle incoming audio chunk"""
        audio_data = data.get("audio_data", "")
        chunk_index = data.get("chunk_index", 0)
        
        # Update session stats
        self.client_sessions[client_id]["audio_chunks_received"] += 1
        
        # For demo purposes, simulate audio processing
        await asyncio.sleep(0.01)  # Simulate processing delay
        
        # Send acknowledgment
        await self._send_to_client(client_id, {
            "type": "audio_chunk_received",
            "chunk_index": chunk_index,
            "status": "processed"
        })
        
        # Simulate transcription after collecting enough chunks
        if chunk_index > 0 and chunk_index % 10 == 0:  # Every 10 chunks
            await self._simulate_transcription(client_id, f"Transcribed audio chunk batch {chunk_index//10}")
    
    async def _handle_voice_command(self, client_id: str, data: Dict[str, Any]):
        """Handle complete voice command"""
        command_text = data.get("command", "")
        confidence = data.get("confidence", 0.8)
        
        logger.info(f"Voice command received from {client_id}: {command_text}")
        
        # Send command to Guardian AI for processing
        try:
            result = await self.guardian_ai.process_command(
                command="PROCESS_VOICE_COMMAND",
                args={
                    "voice_input": command_text,
                    "confidence": confidence,
                    "client_id": client_id
                },
                command_id=str(uuid.uuid4()),
                user_id=client_id
            )
            
            # Send response back to client
            await self._send_to_client(client_id, {
                "type": "command_processed",
                "result": result,
                "original_command": command_text
            })
            
            # Generate voice response
            await self._generate_voice_response(client_id, result.get("message", "Command processed"))
            
        except Exception as e:
            logger.error(f"Voice command processing error: {e}")
            await self._send_error(client_id, f"Command processing failed: {str(e)}")
    
    async def _handle_transcription(self, client_id: str, data: Dict[str, Any]):
        """Handle transcription data"""
        transcription = data.get("text", "")
        confidence = data.get("confidence", 0.8)
        
        # Update session stats
        self.client_sessions[client_id]["transcriptions_sent"] += 1
        
        # Send to Guardian AI if confidence is high enough
        if confidence > 0.7:
            await self._handle_voice_command(client_id, {
                "command": transcription,
                "confidence": confidence
            })
        else:
            await self._send_to_client(client_id, {
                "type": "transcription_low_confidence",
                "message": "Please repeat your command - transcription confidence too low",
                "confidence": confidence
            })
    
    async def _handle_start_recording(self, client_id: str):
        """Handle start recording signal"""
        self.client_sessions[client_id]["recording_active"] = True
        self.audio_buffer[client_id] = b""
        
        await self._send_to_client(client_id, {
            "type": "recording_started",
            "message": "🎤 Recording started - AURA is listening",
            "status": "listening"
        })
        
        # Update AURA status
        if self.guardian_ai.event_stream:
            await self.guardian_ai.event_stream.send_chat_message(
                sender="AURA",
                message="🎤 Listening...",
                user_id=client_id
            )
    
    async def _handle_stop_recording(self, client_id: str):
        """Handle stop recording signal"""
        self.client_sessions[client_id]["recording_active"] = False
        
        await self._send_to_client(client_id, {
            "type": "recording_stopped",
            "message": "🎤 Recording stopped - Processing your command",
            "status": "processing"
        })
        
        # Process accumulated audio
        await self._process_accumulated_audio(client_id)
    
    async def _process_accumulated_audio(self, client_id: str):
        """Process accumulated audio buffer"""
        audio_data = self.audio_buffer.get(client_id, b"")
        
        if len(audio_data) > 0:
            # Simulate speech-to-text processing
            await asyncio.sleep(1.0)  # Simulate processing time
            
            # Simulate transcription result
            simulated_transcription = "Activate the security guardian and run a full system diagnostic"
            confidence = 0.85
            
            await self._handle_voice_command(client_id, {
                "command": simulated_transcription,
                "confidence": confidence
            })
            
            # Clear buffer
            self.audio_buffer[client_id] = b""
        else:
            await self._send_to_client(client_id, {
                "type": "no_audio_detected",
                "message": "No audio detected - please try speaking again"
            })
    
    async def _simulate_transcription(self, client_id: str, transcription: str):
        """Simulate real-time transcription"""
        await self._send_to_client(client_id, {
            "type": "transcription_update",
            "text": transcription,
            "confidence": 0.85,
            "final": False
        })
    
    async def _generate_voice_response(self, client_id: str, response_text: str):
        """Generate voice response for client"""
        try:
            # Update session stats
            self.client_sessions[client_id]["synthesis_responses"] += 1
            
            # Simulate text-to-speech processing
            await asyncio.sleep(0.5)  # Simulate synthesis delay
            
            # Send voice synthesis result
            await self._send_to_client(client_id, {
                "type": "voice_synthesis_ready",
                "text": response_text,
                "audio_url": f"/api/voice/synthesis/{uuid.uuid4()}",  # Simulated audio URL
                "duration_ms": len(response_text) * 50  # Approximate duration
            })
            
            # Send synthesis complete event
            await self._send_to_client(client_id, {
                "type": "synthesis_complete",
                "message": "🔊 AURA response ready",
                "status": "ready_to_play"
            })
            
            # Notify Guardian AI
            if self.guardian_ai.event_stream:
                voice_event = GuardianEvent(
                    type=EventType.VOICE_DATA,
                    payload=VoiceDataPayload(
                        client_id=client_id,
                        data_type="synthesis_complete",
                        data={"text": response_text, "duration_ms": len(response_text) * 50}
                    )
                )
                await self.guardian_ai.event_stream.broadcast_event(voice_event)
        
        except Exception as e:
            logger.error(f"Voice synthesis error: {e}")
            await self._send_error(client_id, f"Voice synthesis failed: {str(e)}")
    
    async def _send_to_client(self, client_id: str, message: Dict[str, Any]):
        """Send message to specific client"""
        if client_id not in self.active_clients:
            return
        
        try:
            websocket = self.active_clients[client_id]
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.error(f"Error sending to voice client {client_id}: {e}")
            await self.unregister_client(client_id)
    
    async def _send_error(self, client_id: str, error_message: str):
        """Send error message to client"""
        await self._send_to_client(client_id, {
            "type": "error",
            "message": error_message,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    async def broadcast_voice_event(self, event_type: str, data: Any):
        """Broadcast voice event to all connected clients"""
        message = {
            "type": "voice_broadcast",
            "event_type": event_type,
            "data": data,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        disconnected_clients = []
        for client_id, websocket in self.active_clients.items():
            try:
                await websocket.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error broadcasting to voice client {client_id}: {e}")
                disconnected_clients.append(client_id)
        
        # Clean up disconnected clients
        for client_id in disconnected_clients:
            await self.unregister_client(client_id)
    
    async def get_voice_analytics(self) -> Dict[str, Any]:
        """Get voice processing analytics"""
        total_clients = len(self.active_clients)
        total_sessions = len(self.client_sessions)
        
        analytics = {
            "active_voice_clients": total_clients,
            "total_sessions": total_sessions,
            "session_details": {}
        }
        
        for client_id, session in self.client_sessions.items():
            session_duration = (datetime.utcnow() - session["connected_at"]).total_seconds()
            analytics["session_details"][client_id] = {
                "duration_seconds": session_duration,
                "audio_chunks_received": session["audio_chunks_received"],
                "transcriptions_sent": session["transcriptions_sent"],
                "synthesis_responses": session["synthesis_responses"],
                "session_active": session.get("session_active", False)
            }
        
        return analytics
    
    async def simulate_aura_voice_greeting(self, client_id: str):
        """Simulate AURA's voice greeting for new clients"""
        greeting_text = "Welcome to the SOVR Empire Command Center. I am AURA, your Guardian AI. How may I assist you today?"
        
        await self._generate_voice_response(client_id, greeting_text)
    
    async def process_emergency_voice_command(self, client_id: str, command: str):
        """Process emergency voice commands with high priority"""
        logger.warning(f"Emergency voice command from {client_id}: {command}")
        
        # Send immediate acknowledgment
        await self._send_to_client(client_id, {
            "type": "emergency_acknowledged",
            "message": "🚨 Emergency command received - AURA responding immediately",
            "command": command
        })
        
        # Process through Guardian AI with high priority
        try:
            result = await self.guardian_ai.process_command(
                command="EMERGENCY_SHUTDOWN" if "emergency" in command.lower() else "PROCESS_VOICE_COMMAND",
                args={
                    "voice_input": command,
                    "priority": "EMERGENCY",
                    "client_id": client_id
                },
                command_id=str(uuid.uuid4()),
                user_id=client_id
            )
            
            # Generate immediate voice response
            await self._generate_voice_response(
                client_id, 
                f"Emergency command processed: {result.get('message', 'Command executed')}"
            )
            
        except Exception as e:
            logger.error(f"Emergency command processing error: {e}")
            await self._send_error(client_id, f"Emergency command failed: {str(e)}")
    
    async def get_client_count(self) -> int:
        """Get number of active voice clients"""
        return len(self.active_clients)
    
    async def disconnect_all_clients(self):
        """Disconnect all voice clients (emergency shutdown)"""
        logger.warning("🚨 Disconnecting all voice clients")
        
        for client_id, websocket in list(self.active_clients.items()):
            try:
                await websocket.send_text(json.dumps({
                    "type": "system_shutdown",
                    "message": "🚨 System shutdown initiated - Voice services going offline"
                }))
                await websocket.close()
            except Exception as e:
                logger.error(f"Error disconnecting voice client {client_id}: {e}")
            finally:
                await self.unregister_client(client_id)
    
    async def send_system_announcement(self, message: str):
        """Send system announcement to all voice clients"""
        announcement = {
            "type": "system_announcement",
            "message": f"📢 {message}",
            "timestamp": datetime.utcnow().isoformat(),
            "from": "AURA_SYSTEM"
        }
        
        await self.broadcast_voice_event("system_announcement", announcement)
    
    async def health_check(self) -> Dict[str, Any]:
        """Voice processor health check"""
        return {
            "status": "healthy",
            "active_clients": len(self.active_clients),
            "total_sessions": len(self.client_sessions),
            "processing_enabled": self._processing,
            "audio_buffer_sizes": {
                client_id: len(buffer) 
                for client_id, buffer in self.audio_buffer.items()
            }
        }
