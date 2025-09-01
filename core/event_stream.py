"""
Event Stream Manager for Server-Sent Events
Manages real-time event streaming to frontend clients
"""

import asyncio
import json
import logging
from collections import defaultdict, deque
from datetime import datetime
from typing import Dict, List, Optional, Set, AsyncGenerator
import uuid

from models.guardian_events import GuardianEvent, EventType, LogLevel, LogEntryPayload
from core.config import settings

logger = logging.getLogger(__name__)

class EventStreamManager:
    """Manages Server-Sent Events streaming to multiple clients"""
    
    def __init__(self):
        self._clients: Dict[str, asyncio.Queue] = {}
        self._event_buffer: deque = deque(maxlen=settings.EVENT_STREAM_BUFFER_SIZE)
        self._client_metadata: Dict[str, Dict] = {}
        self._running = False
        
    async def add_client(self, client_id: str) -> asyncio.Queue:
        """Add a new SSE client"""
        client_queue = asyncio.Queue(maxsize=100)
        self._clients[client_id] = client_queue
        self._client_metadata[client_id] = {
            "connected_at": datetime.utcnow(),
            "events_sent": 0,
            "last_activity": datetime.utcnow()
        }
        
        logger.info(f"SSE client added: {client_id}")
        
        # Send buffered events to new client
        for event in self._event_buffer:
            try:
                await client_queue.put(event)
            except asyncio.QueueFull:
                logger.warning(f"Client queue full for {client_id}, skipping buffered event")
        
        return client_queue
    
    async def remove_client(self, client_id: str):
        """Remove an SSE client"""
        if client_id in self._clients:
            del self._clients[client_id]
        if client_id in self._client_metadata:
            del self._client_metadata[client_id]
        logger.info(f"SSE client removed: {client_id}")
    
    async def broadcast_event(self, event: GuardianEvent):
        """Broadcast an event to all connected clients"""
        # Add to buffer for new clients
        self._event_buffer.append(event)
        
        # Send to all connected clients
        disconnected_clients = []
        
        for client_id, client_queue in self._clients.items():
            try:
                await client_queue.put(event)
                self._client_metadata[client_id]["events_sent"] += 1
                self._client_metadata[client_id]["last_activity"] = datetime.utcnow()
            except asyncio.QueueFull:
                logger.warning(f"Client queue full for {client_id}, dropping event")
            except Exception as e:
                logger.error(f"Error sending event to client {client_id}: {e}")
                disconnected_clients.append(client_id)
        
        # Clean up disconnected clients
        for client_id in disconnected_clients:
            await self.remove_client(client_id)
        
        logger.debug(f"Event broadcasted to {len(self._clients)} clients: {event.type}")
    
    async def subscribe(self, client_id: str) -> AsyncGenerator[GuardianEvent, None]:
        """Subscribe to event stream for a specific client"""
        client_queue = await self.add_client(client_id)
        
        try:
            while True:
                try:
                    # Wait for next event with timeout
                    event = await asyncio.wait_for(client_queue.get(), timeout=30.0)
                    yield event
                except asyncio.TimeoutError:
                    # Send heartbeat event
                    heartbeat = GuardianEvent(
                        type=EventType.LOG_ENTRY,
                        payload=LogEntryPayload(
                            level=LogLevel.DEBUG,
                            message="Heartbeat",
                            service="event_stream"
                        )
                    )
                    yield heartbeat
                except Exception as e:
                    logger.error(f"Error in event subscription for {client_id}: {e}")
                    break
        finally:
            await self.remove_client(client_id)
    
    async def unsubscribe(self, client_id: str):
        """Unsubscribe a client from the event stream"""
        await self.remove_client(client_id)
    
    async def send_log_entry(self, level: LogLevel, message: str, service: Optional[str] = None):
        """Convenience method to send log entries"""
        event = GuardianEvent(
            type=EventType.LOG_ENTRY,
            payload=LogEntryPayload(
                level=level,
                message=message,
                service=service
            )
        )
        await self.broadcast_event(event)
    
    async def send_system_alert(self, severity: str, title: str, description: str, 
                               service: Optional[str] = None):
        """Send a system alert event"""
        from models.guardian_events import SystemAlertPayload
        
        event = GuardianEvent(
            type=EventType.SYSTEM_ALERT,
            payload=SystemAlertPayload(
                alert_id=str(uuid.uuid4()),
                severity=severity,
                title=title,
                description=description,
                service=service
            )
        )
        await self.broadcast_event(event)
    
    async def send_agent_status_change(self, agent_name: str, new_status: str, 
                                     previous_status: Optional[str] = None,
                                     task_description: Optional[str] = None):
        """Send agent status change event"""
        from models.guardian_events import AgentStatusPayload, AgentStatus
        
        event = GuardianEvent(
            type=EventType.AGENT_STATUS_CHANGE,
            payload=AgentStatusPayload(
                agent_name=agent_name,
                status=AgentStatus(new_status),
                previous_status=AgentStatus(previous_status) if previous_status else None,
                task_description=task_description
            )
        )
        await self.broadcast_event(event)
    
    async def send_chat_message(self, sender: str, message: str, 
                               agent_id: Optional[str] = None,
                               user_id: Optional[str] = None):
        """Send a chat message event"""
        from models.guardian_events import ChatMessagePayload
        
        event = GuardianEvent(
            type=EventType.CHAT_MESSAGE,
            payload=ChatMessagePayload(
                sender=sender,
                message=message,
                agent_id=agent_id,
                user_id=user_id
            )
        )
        await self.broadcast_event(event)
    
    async def send_cognitive_step(self, step_id: str, agent_name: str, step_type: str,
                                 description: str, progress: float = 0.0):
        """Send a cognitive step event for AI reasoning visualization"""
        from models.guardian_events import CognitiveStepPayload
        
        event = GuardianEvent(
            type=EventType.COGNITIVE_STEP,
            payload=CognitiveStepPayload(
                step_id=step_id,
                agent_name=agent_name,
                step_type=step_type,
                description=description,
                progress=progress
            )
        )
        await self.broadcast_event(event)
    
    async def send_metric_update(self, service_name: str, metric_name: str, 
                                value: float, unit: Optional[str] = None):
        """Send a metric update event"""
        from models.guardian_events import MetricUpdatePayload
        
        event = GuardianEvent(
            type=EventType.METRIC_UPDATE,
            payload=MetricUpdatePayload(
                service_name=service_name,
                metric_name=metric_name,
                value=value,
                unit=unit
            )
        )
        await self.broadcast_event(event)
    
    async def send_security_event(self, event_type: str, severity: str, description: str,
                                 source_ip: Optional[str] = None,
                                 affected_service: Optional[str] = None):
        """Send a security event"""
        from models.guardian_events import SecurityEventPayload
        
        event = GuardianEvent(
            type=EventType.SECURITY_EVENT,
            payload=SecurityEventPayload(
                event_id=str(uuid.uuid4()),
                event_type=event_type,
                severity=severity,
                description=description,
                source_ip=source_ip,
                affected_service=affected_service
            )
        )
        await self.broadcast_event(event)
    
    async def send_state_update(self, component: str, field: str, old_value, new_value):
        """Send a state update event"""
        from models.guardian_events import StateUpdatePayload
        
        event = GuardianEvent(
            type=EventType.STATE_UPDATE,
            payload=StateUpdatePayload(
                component=component,
                field=field,
                old_value=old_value,
                new_value=new_value
            )
        )
        await self.broadcast_event(event)
    
    async def send_full_state_sync(self, full_state: Dict):
        """Send a full state synchronization event"""
        event = GuardianEvent(
            type=EventType.FULL_STATE_SYNC,
            payload=full_state
        )
        await self.broadcast_event(event)
    
    def get_client_count(self) -> int:
        """Get the number of connected clients"""
        return len(self._clients)
    
    def get_client_stats(self) -> Dict:
        """Get statistics about connected clients"""
        stats = {
            "total_clients": len(self._clients),
            "total_events_buffered": len(self._event_buffer),
            "clients": {}
        }
        
        for client_id, metadata in self._client_metadata.items():
            stats["clients"][client_id] = {
                "connected_duration_seconds": (
                    datetime.utcnow() - metadata["connected_at"]
                ).total_seconds(),
                "events_sent": metadata["events_sent"],
                "last_activity": metadata["last_activity"].isoformat()
            }
        
        return stats
    
    async def cleanup_stale_clients(self):
        """Remove clients that haven't been active recently"""
        current_time = datetime.utcnow()
        stale_clients = []
        
        for client_id, metadata in self._client_metadata.items():
            time_since_activity = (current_time - metadata["last_activity"]).total_seconds()
            if time_since_activity > 300:  # 5 minutes
                stale_clients.append(client_id)
        
        for client_id in stale_clients:
            await self.remove_client(client_id)
            logger.info(f"Removed stale client: {client_id}")
    
    async def start_background_tasks(self):
        """Start background maintenance tasks"""
        self._running = True
        
        async def cleanup_task():
            while self._running:
                try:
                    await self.cleanup_stale_clients()
                    await asyncio.sleep(60)  # Run every minute
                except Exception as e:
                    logger.error(f"Error in cleanup task: {e}")
                    await asyncio.sleep(60)
        
        asyncio.create_task(cleanup_task())
    
    async def stop_background_tasks(self):
        """Stop background maintenance tasks"""
        self._running = False
