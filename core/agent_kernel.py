"""
Agent Kernel - Multi-Agent Management System
Manages multiple AI specialist instances for the SOVR Empire
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

from models.guardian_events import AgentStatus, AgentState
from core.config import settings, AGENT_DEFINITIONS
from core.system_state import SystemStateManager
from core.event_stream import EventStreamManager

logger = logging.getLogger(__name__)

class AgentInstance:
    """Individual AI agent instance"""
    
    def __init__(self, agent_name: str, agent_config: Dict, event_stream: EventStreamManager):
        self.agent_name = agent_name
        self.agent_id = str(uuid.uuid4())
        self.config = agent_config
        self.event_stream = event_stream
        self.status = AgentStatus.OFFLINE
        self.current_task = None
        self.session_start = None
        self.conversation_history = []
        self.context = {}
        self.ai_client = None
        self._active = False
        
    async def activate(self, context: Dict[str, Any] = None):
        """Activate the agent instance"""
        self.status = AgentStatus.PROCESSING
        self.session_start = datetime.utcnow()
        self.context = context or {}
        self._active = True
        
        # Send status change event
        await self.event_stream.send_agent_status_change(
            agent_name=self.agent_name,
            new_status=self.status.value,
            previous_status=AgentStatus.OFFLINE.value,
            task_description=context.get("task_description") if context else None
        )
        
        # Send activation message
        await self.event_stream.send_chat_message(
            sender=self.config["name"],
            message=f"🟢 {self.config['name']} activated and ready to assist.",
            agent_id=self.agent_id
        )
        
        self.status = AgentStatus.IDLE
        await self.event_stream.send_agent_status_change(
            agent_name=self.agent_name,
            new_status=self.status.value,
            previous_status=AgentStatus.PROCESSING.value
        )
        
        logger.info(f"Agent {self.agent_name} activated with ID {self.agent_id}")
    
    async def deactivate(self):
        """Deactivate the agent instance"""
        previous_status = self.status
        self.status = AgentStatus.OFFLINE
        self._active = False
        
        # Send deactivation message
        await self.event_stream.send_chat_message(
            sender=self.config["name"],
            message=f"⚫ {self.config['name']} going offline. Task complete.",
            agent_id=self.agent_id
        )
        
        # Send status change event
        await self.event_stream.send_agent_status_change(
            agent_name=self.agent_name,
            new_status=self.status.value,
            previous_status=previous_status.value
        )
        
        # Clear session data
        self.session_start = None
        self.current_task = None
        self.conversation_history = []
        self.context = {}
        
        logger.info(f"Agent {self.agent_name} deactivated")
    
    async def process_task(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Process a specific task"""
        if not self._active:
            raise ValueError(f"Agent {self.agent_name} is not active")
        
        self.status = AgentStatus.PROCESSING
        self.current_task = task
        
        # Update context
        if context:
            self.context.update(context)
        
        # Send status change
        await self.event_stream.send_agent_status_change(
            agent_name=self.agent_name,
            new_status=self.status.value,
            task_description=task
        )
        
        try:
            # Simulate AI processing
            result = await self._simulate_ai_processing(task)
            
            self.status = AgentStatus.SPEAKING
            await self.event_stream.send_agent_status_change(
                agent_name=self.agent_name,
                new_status=self.status.value
            )
            
            # Send result message
            await self.event_stream.send_chat_message(
                sender=self.config["name"],
                message=result["message"],
                agent_id=self.agent_id
            )
            
            # Return to idle
            self.status = AgentStatus.IDLE
            self.current_task = None
            await self.event_stream.send_agent_status_change(
                agent_name=self.agent_name,
                new_status=self.status.value
            )
            
            return result
            
        except Exception as e:
            self.status = AgentStatus.ERROR
            await self.event_stream.send_agent_status_change(
                agent_name=self.agent_name,
                new_status=self.status.value
            )
            
            error_msg = f"Task processing failed: {str(e)}"
            await self.event_stream.send_chat_message(
                sender=self.config["name"],
                message=f"❌ {error_msg}",
                agent_id=self.agent_id
            )
            
            raise Exception(error_msg)
    
    async def _simulate_ai_processing(self, task: str) -> Dict[str, Any]:
        """Simulate AI processing for demonstration purposes"""
        # Add realistic processing delay
        await asyncio.sleep(2.0)
        
        # Generate context-appropriate response based on agent type
        if self.agent_name == "chief_of_staff":
            return {
                "success": True,
                "message": f"📋 Task analyzed. I've broken down '{task}' into actionable steps and coordinated the necessary resources.",
                "data": {
                    "steps": ["Step 1: Analysis", "Step 2: Planning", "Step 3: Execution"],
                    "timeline": "2-3 business days",
                    "resources_needed": ["Team coordination", "Budget approval"]
                }
            }
        elif self.agent_name == "fintech_architect":
            return {
                "success": True,
                "message": f"🏗️ Technical analysis complete. I've designed the architecture for '{task}' with security and scalability in mind.",
                "data": {
                    "architecture": "Microservices with API Gateway",
                    "security_level": "Enterprise",
                    "estimated_cost": "$2,500-5,000",
                    "implementation_time": "2-4 weeks"
                }
            }
        elif self.agent_name == "creative_officer":
            return {
                "success": True,
                "message": f"🎨 Creative concept developed. I've designed an engaging user experience for '{task}' that aligns with SOVR brand guidelines.",
                "data": {
                    "design_concept": "Modern, clean interface with subtle animations",
                    "color_scheme": "SOVR dark theme with accent colors",
                    "user_flows": 3,
                    "prototyping_time": "1-2 weeks"
                }
            }
        elif self.agent_name == "security_guardian":
            return {
                "success": True,
                "message": f"🛡️ Security assessment completed. I've evaluated '{task}' and implemented appropriate safeguards.",
                "data": {
                    "security_rating": "HIGH",
                    "vulnerabilities_found": 0,
                    "mitigations_applied": ["Input validation", "Access controls", "Encryption"],
                    "next_review": "30 days"
                }
            }
        elif self.agent_name == "legal_counsel":
            return {
                "success": True,
                "message": f"⚖️ Legal review complete. I've assessed '{task}' for compliance and regulatory requirements.",
                "data": {
                    "compliance_status": "APPROVED",
                    "regulatory_requirements": ["KYC", "AML", "Data Protection"],
                    "risk_level": "LOW",
                    "recommendations": ["Maintain audit trail", "Regular compliance reviews"]
                }
            }
        else:
            return {
                "success": True,
                "message": f"✅ Task '{task}' processed successfully by {self.config['name']}.",
                "data": {"task": task, "status": "completed"}
            }
    
    def get_state(self) -> AgentState:
        """Get current agent state"""
        session_duration = 0
        if self.session_start:
            session_duration = int((datetime.utcnow() - self.session_start).total_seconds())
        
        return AgentState(
            name=self.agent_name,
            status=self.status,
            agent_id=self.agent_id if self._active else None,
            current_task=self.current_task,
            session_duration_seconds=session_duration,
            capabilities=self.config.get("capabilities", [])
        )

class AgentKernel:
    """Multi-agent kernel for managing AI specialist instances"""
    
    def __init__(self, system_state: SystemStateManager, event_stream: EventStreamManager):
        self.system_state = system_state
        self.event_stream = event_stream
        self.agents: Dict[str, AgentInstance] = {}
        self.active_agents: Dict[str, AgentInstance] = {}
        self.task_queue = asyncio.Queue()
        self._running = False
        
        # Initialize agent instances
        self._initialize_agents()
    
    def _initialize_agents(self):
        """Initialize all agent instances"""
        for agent_name, agent_config in AGENT_DEFINITIONS.items():
            agent_instance = AgentInstance(agent_name, agent_config, self.event_stream)
            self.agents[agent_name] = agent_instance
            logger.info(f"Initialized agent: {agent_name}")
    
    async def activate_agent(self, agent_name: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Activate a specific agent"""
        if agent_name not in self.agents:
            raise ValueError(f"Unknown agent: {agent_name}")
        
        if len(self.active_agents) >= settings.MAX_CONCURRENT_AGENTS:
            raise ValueError("Maximum concurrent agents reached")
        
        agent = self.agents[agent_name]
        
        if agent_name in self.active_agents:
            return {
                "success": False,
                "message": f"Agent {agent_name} is already active",
                "agent_id": agent.agent_id
            }
        
        # Activate the agent
        await agent.activate(context)
        self.active_agents[agent_name] = agent
        
        # Update system state
        await self.system_state.update_agent_status(agent_name, agent.get_state())
        
        return {
            "success": True,
            "message": f"Agent {agent_name} activated successfully",
            "agent_id": agent.agent_id,
            "capabilities": agent.config.get("capabilities", [])
        }
    
    async def deactivate_agent(self, agent_name: str):
        """Deactivate a specific agent"""
        if agent_name not in self.active_agents:
            raise ValueError(f"Agent {agent_name} is not active")
        
        agent = self.active_agents[agent_name]
        await agent.deactivate()
        
        # Remove from active agents
        del self.active_agents[agent_name]
        
        # Update system state
        await self.system_state.update_agent_status(agent_name, agent.get_state())
    
    async def deactivate_all_agents(self):
        """Deactivate all active agents"""
        active_agent_names = list(self.active_agents.keys())
        for agent_name in active_agent_names:
            try:
                await self.deactivate_agent(agent_name)
            except Exception as e:
                logger.error(f"Error deactivating agent {agent_name}: {e}")
    
    async def assign_task(self, agent_name: str, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Assign a task to a specific agent"""
        if agent_name not in self.active_agents:
            # Auto-activate agent if not active
            await self.activate_agent(agent_name, context)
        
        agent = self.active_agents[agent_name]
        result = await agent.process_task(task, context)
        
        # Update system state
        await self.system_state.update_agent_status(agent_name, agent.get_state())
        
        return result
    
    async def handoff_task(self, from_agent: str, to_agent: str, task_context: Dict[str, Any] = None):
        """Hand off a task from one agent to another"""
        # Get context from source agent if active
        if from_agent in self.active_agents:
            source_agent = self.active_agents[from_agent]
            if not task_context:
                task_context = source_agent.context.copy()
            
            # Add conversation history
            task_context["previous_conversation"] = source_agent.conversation_history[-5:]  # Last 5 messages
            
            # Deactivate source agent
            await self.deactivate_agent(from_agent)
        
        # Activate target agent with context
        await self.activate_agent(to_agent, task_context)
        
        # Send handoff message
        await self.event_stream.send_chat_message(
            sender="AGENT_KERNEL",
            message=f"🔄 Task handed off from {from_agent} to {to_agent}"
        )
    
    async def get_agent_status(self) -> Dict[str, AgentState]:
        """Get status of all agents"""
        agent_states = {}
        
        for agent_name, agent in self.agents.items():
            agent_states[agent_name] = agent.get_state()
        
        return agent_states
    
    async def get_active_agents(self) -> List[str]:
        """Get list of currently active agent names"""
        return list(self.active_agents.keys())
    
    async def broadcast_to_agents(self, message: str, exclude_agent: Optional[str] = None):
        """Broadcast a message to all active agents"""
        for agent_name, agent in self.active_agents.items():
            if exclude_agent and agent_name == exclude_agent:
                continue
            
            await self.event_stream.send_chat_message(
                sender="BROADCAST",
                message=f"📢 {message}",
                agent_id=agent.agent_id
            )
    
    async def emergency_shutdown(self):
        """Emergency shutdown of all agents"""
        logger.warning("🚨 Emergency shutdown initiated")
        
        await self.event_stream.send_chat_message(
            sender="AGENT_KERNEL",
            message="🚨 Emergency shutdown: Deactivating all agents"
        )
        
        # Force deactivate all agents
        for agent_name in list(self.active_agents.keys()):
            try:
                await self.deactivate_agent(agent_name)
            except Exception as e:
                logger.error(f"Error during emergency shutdown of {agent_name}: {e}")
    
    async def get_agent_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for all agents"""
        metrics = {
            "total_agents": len(self.agents),
            "active_agents": len(self.active_agents),
            "max_concurrent": settings.MAX_CONCURRENT_AGENTS,
            "agent_details": {}
        }
        
        for agent_name, agent in self.agents.items():
            session_duration = 0
            if agent.session_start:
                session_duration = (datetime.utcnow() - agent.session_start).total_seconds()
            
            metrics["agent_details"][agent_name] = {
                "status": agent.status.value,
                "active": agent._active,
                "session_duration_seconds": session_duration,
                "tasks_completed": len(agent.conversation_history),
                "current_task": agent.current_task,
                "capabilities": agent.config.get("capabilities", [])
            }
        
        return metrics
    
    async def start_background_monitoring(self):
        """Start background monitoring tasks"""
        self._running = True
        
        # Start agent health monitoring
        asyncio.create_task(self._monitor_agent_health())
        
        # Start session timeout monitoring
        asyncio.create_task(self._monitor_session_timeouts())
        
        logger.info("🤖 Agent Kernel background monitoring started")
    
    async def _monitor_agent_health(self):
        """Monitor agent health and performance"""
        while self._running:
            try:
                # Check for stuck agents
                current_time = datetime.utcnow()
                
                for agent_name, agent in self.active_agents.items():
                    if agent.status == AgentStatus.PROCESSING:
                        # Check if agent has been processing too long
                        if agent.session_start:
                            processing_time = (current_time - agent.session_start).total_seconds()
                            if processing_time > settings.AGENT_TIMEOUT_SECONDS:
                                logger.warning(f"Agent {agent_name} timeout detected")
                                
                                # Set error status
                                agent.status = AgentStatus.ERROR
                                await self.event_stream.send_agent_status_change(
                                    agent_name=agent_name,
                                    new_status=agent.status.value
                                )
                                
                                await self.event_stream.send_system_alert(
                                    severity="medium",
                                    title=f"Agent Timeout: {agent_name}",
                                    description=f"Agent {agent_name} has been processing for {processing_time:.1f} seconds",
                                    service="agent_kernel"
                                )
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"Agent health monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def _monitor_session_timeouts(self):
        """Monitor and cleanup inactive agent sessions"""
        while self._running:
            try:
                current_time = datetime.utcnow()
                timeout_threshold = current_time - timedelta(hours=1)  # 1 hour timeout
                
                inactive_agents = []
                for agent_name, agent in self.active_agents.items():
                    if (agent.status == AgentStatus.IDLE and 
                        agent.session_start and 
                        agent.session_start < timeout_threshold):
                        inactive_agents.append(agent_name)
                
                # Deactivate inactive agents
                for agent_name in inactive_agents:
                    logger.info(f"Auto-deactivating inactive agent: {agent_name}")
                    await self.deactivate_agent(agent_name)
                
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                logger.error(f"Session timeout monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def get_agent_conversation_history(self, agent_name: str) -> List[Dict]:
        """Get conversation history for a specific agent"""
        if agent_name not in self.agents:
            raise ValueError(f"Unknown agent: {agent_name}")
        
        return self.agents[agent_name].conversation_history
    
    async def update_agent_context(self, agent_name: str, context_update: Dict[str, Any]):
        """Update context for an active agent"""
        if agent_name not in self.active_agents:
            raise ValueError(f"Agent {agent_name} is not active")
        
        agent = self.active_agents[agent_name]
        agent.context.update(context_update)
        
        await self.event_stream.send_chat_message(
            sender=agent.config["name"],
            message="📝 Context updated. Adapting to new information.",
            agent_id=agent.agent_id
        )
    
    async def shutdown(self):
        """Shutdown the agent kernel"""
        self._running = False
        
        logger.info("🔄 Shutting down Agent Kernel...")
        
        # Deactivate all agents
        await self.deactivate_all_agents()
        
        await self.event_stream.send_chat_message(
            sender="AGENT_KERNEL",
            message="🔄 Agent Kernel shutdown complete. All agents offline."
        )
        
        logger.info("✅ Agent Kernel shutdown complete")
