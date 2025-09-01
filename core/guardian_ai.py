"""
Guardian AI - The Central Intelligence System
AURA's core AI system for command processing and multi-agent orchestration
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any

from models.guardian_events import (
    GuardianEvent, GuardianCommand, EventType, LogLevel, 
    ChatMessagePayload, CognitiveStepPayload, CommandExecutedPayload,
    SystemStatus, AgentStatus
)
from core.config import settings, AGENT_DEFINITIONS
from core.agent_kernel import AgentKernel
from core.system_state import SystemStateManager
from core.event_stream import EventStreamManager

logger = logging.getLogger(__name__)

class GuardianAI:
    """The Guardian AI - AURA's central intelligence system"""
    
    def __init__(self, agent_kernel: AgentKernel, system_state: SystemStateManager, 
                 event_stream: EventStreamManager):
        self.agent_kernel = agent_kernel
        self.system_state = system_state
        self.event_stream = event_stream
        self.command_queue = asyncio.Queue()
        self.active_sessions = {}
        self.cognitive_processes = {}
        self._monitoring = False
        
        # AI Client (will be initialized based on available API keys)
        self.ai_client = None
        self._initialize_ai_client()
    
    def _initialize_ai_client(self):
        """Initialize AI client based on available API keys"""
        try:
            if settings.OPENAI_API_KEY:
                import openai
                self.ai_client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
                self.ai_provider = "openai"
                logger.info("✅ OpenAI client initialized")
            elif settings.ANTHROPIC_API_KEY:
                import anthropic
                self.ai_client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
                self.ai_provider = "anthropic"
                logger.info("✅ Anthropic client initialized")
            else:
                logger.warning("⚠️ No AI API keys configured - using simulation mode")
                self.ai_provider = "simulation"
        except ImportError as e:
            logger.warning(f"⚠️ AI client library not available: {e} - using simulation mode")
            self.ai_provider = "simulation"
    
    async def process_command(self, command: str, args: Dict[str, Any], 
                             command_id: str, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Process a Guardian command with full cognitive visualization"""
        start_time = time.time()
        
        try:
            # Announce command processing start
            await self.event_stream.send_chat_message(
                sender="AURA",
                message=f"Processing command: {command}",
                user_id=user_id
            )
            
            # Create cognitive process
            cognitive_id = str(uuid.uuid4())
            self.cognitive_processes[cognitive_id] = {
                "command": command,
                "args": args,
                "start_time": start_time,
                "steps": []
            }
            
            # Step 1: Analyzing command
            await self._send_cognitive_step(
                cognitive_id, "AURA", "analyzing", 
                f"Analyzing command: {command}", 0.1
            )
            
            # Process based on command type
            result = await self._execute_command(command, args, cognitive_id, user_id)
            
            # Step 4: Command complete
            await self._send_cognitive_step(
                cognitive_id, "AURA", "reflecting", 
                "Command execution complete", 1.0
            )
            
            # Calculate execution time
            execution_time = (time.time() - start_time) * 1000
            
            # Broadcast command executed event
            command_event = GuardianEvent(
                type=EventType.COMMAND_EXECUTED,
                payload=CommandExecutedPayload(
                    command_id=command_id,
                    command=GuardianCommand(command),
                    args=args,
                    success=result.get("success", True),
                    result=result.get("data"),
                    execution_time_ms=execution_time
                )
            )
            await self.event_stream.broadcast_event(command_event)
            
            # Send completion message
            await self.event_stream.send_chat_message(
                sender="AURA",
                message=result.get("message", "Command completed successfully"),
                user_id=user_id
            )
            
            return result
            
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            error_msg = f"Command execution failed: {str(e)}"
            
            logger.error(f"Guardian AI command error: {e}")
            
            # Send error event
            command_event = GuardianEvent(
                type=EventType.COMMAND_EXECUTED,
                payload=CommandExecutedPayload(
                    command_id=command_id,
                    command=GuardianCommand(command),
                    args=args,
                    success=False,
                    error=error_msg,
                    execution_time_ms=execution_time
                )
            )
            await self.event_stream.broadcast_event(command_event)
            
            await self.event_stream.send_chat_message(
                sender="AURA",
                message=f"⚠️ {error_msg}",
                user_id=user_id
            )
            
            return {"success": False, "message": error_msg}
    
    async def _execute_command(self, command: str, args: Dict[str, Any], 
                             cognitive_id: str, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Execute specific Guardian commands"""
        
        if command == GuardianCommand.SET_SYSTEM_STATUS:
            return await self._handle_set_system_status(args, cognitive_id)
        
        elif command == GuardianCommand.ACTIVATE_AGENT:
            return await self._handle_activate_agent(args, cognitive_id)
        
        elif command == GuardianCommand.DEACTIVATE_AGENT:
            return await self._handle_deactivate_agent(args, cognitive_id)
        
        elif command == GuardianCommand.RUN_DIAGNOSTICS:
            return await self._handle_run_diagnostics(args, cognitive_id)
        
        elif command == GuardianCommand.PROCESS_VOICE_COMMAND:
            return await self._handle_voice_command(args, cognitive_id, user_id)
        
        elif command == GuardianCommand.GENERATE_REPORT:
            return await self._handle_generate_report(args, cognitive_id)
        
        elif command == GuardianCommand.ANALYZE_THREAT:
            return await self._handle_analyze_threat(args, cognitive_id)
        
        elif command == GuardianCommand.COMPLIANCE_CHECK:
            return await self._handle_compliance_check(args, cognitive_id)
        
        elif command == GuardianCommand.HANDOFF_TASK:
            return await self._handle_handoff_task(args, cognitive_id)
        
        else:
            return {"success": False, "message": f"Unknown command: {command}"}
    
    async def _handle_set_system_status(self, args: Dict, cognitive_id: str) -> Dict[str, Any]:
        """Handle system status change command"""
        await self._send_cognitive_step(
            cognitive_id, "AURA", "executing",
            "Updating system status", 0.5
        )
        
        new_status = args.get("status", "ACTIVE")
        await self.system_state.set_system_status(SystemStatus(new_status))
        
        return {
            "success": True,
            "message": f"System status changed to {new_status}",
            "data": {"new_status": new_status}
        }
    
    async def _handle_activate_agent(self, args: Dict, cognitive_id: str) -> Dict[str, Any]:
        """Handle agent activation command"""
        agent_name = args.get("agent_name")
        context = args.get("context", {})
        
        await self._send_cognitive_step(
            cognitive_id, "AURA", "executing",
            f"Activating agent: {agent_name}", 0.6
        )
        
        result = await self.agent_kernel.activate_agent(agent_name, context)
        
        return {
            "success": True,
            "message": f"Agent {agent_name} activated successfully",
            "data": result
        }
    
    async def _handle_deactivate_agent(self, args: Dict, cognitive_id: str) -> Dict[str, Any]:
        """Handle agent deactivation command"""
        agent_name = args.get("agent_name")
        
        await self._send_cognitive_step(
            cognitive_id, "AURA", "executing",
            f"Deactivating agent: {agent_name}", 0.6
        )
        
        await self.agent_kernel.deactivate_agent(agent_name)
        
        return {
            "success": True,
            "message": f"Agent {agent_name} deactivated successfully"
        }
    
    async def _handle_run_diagnostics(self, args: Dict, cognitive_id: str) -> Dict[str, Any]:
        """Handle diagnostic tests command"""
        diagnostic_type = args.get("type", "full")
        
        await self._send_cognitive_step(
            cognitive_id, "AURA", "executing",
            f"Running {diagnostic_type} diagnostics", 0.7
        )
        
        if diagnostic_type == "network":
            diagnostics = await self.system_state.run_network_diagnostics()
        elif diagnostic_type == "security":
            diagnostics = await self.system_state.run_security_diagnostics()
        else:
            diagnostics = await self.system_state.run_full_diagnostics()
        
        return {
            "success": True,
            "message": f"{diagnostic_type.title()} diagnostics completed",
            "data": diagnostics
        }
    
    async def _handle_voice_command(self, args: Dict, cognitive_id: str, 
                                  user_id: Optional[str] = None) -> Dict[str, Any]:
        """Handle voice command processing"""
        voice_input = args.get("voice_input", "")
        
        await self._send_cognitive_step(
            cognitive_id, "AURA", "processing",
            "Processing voice command", 0.3
        )
        
        # Use AI to interpret voice command
        interpretation = await self._interpret_voice_command(voice_input)
        
        await self._send_cognitive_step(
            cognitive_id, "AURA", "executing",
            f"Executing interpreted command: {interpretation.get('action', 'unknown')}", 0.8
        )
        
        return {
            "success": True,
            "message": f"Voice command processed: {interpretation.get('summary', 'Command executed')}",
            "data": interpretation
        }
    
    async def _handle_generate_report(self, args: Dict, cognitive_id: str) -> Dict[str, Any]:
        """Handle report generation command"""
        report_type = args.get("type", "system_summary")
        
        await self._send_cognitive_step(
            cognitive_id, "AURA", "executing",
            f"Generating {report_type} report", 0.5
        )
        
        # Generate report based on current system state
        report = await self._generate_system_report(report_type)
        
        return {
            "success": True,
            "message": f"{report_type.title()} report generated successfully",
            "data": report
        }
    
    async def _handle_analyze_threat(self, args: Dict, cognitive_id: str) -> Dict[str, Any]:
        """Handle threat analysis command"""
        threat_data = args.get("threat_data", {})
        
        await self._send_cognitive_step(
            cognitive_id, "AURA", "analyzing",
            "Analyzing potential security threat", 0.4
        )
        
        analysis = await self._analyze_security_threat(threat_data)
        
        return {
            "success": True,
            "message": "Threat analysis completed",
            "data": analysis
        }
    
    async def _handle_compliance_check(self, args: Dict, cognitive_id: str) -> Dict[str, Any]:
        """Handle compliance check command"""
        check_type = args.get("type", "full")
        
        await self._send_cognitive_step(
            cognitive_id, "AURA", "executing",
            f"Running {check_type} compliance check", 0.6
        )
        
        compliance_result = await self.system_state.run_compliance_check(check_type)
        
        return {
            "success": True,
            "message": f"{check_type.title()} compliance check completed",
            "data": compliance_result
        }
    
    async def _handle_handoff_task(self, args: Dict, cognitive_id: str) -> Dict[str, Any]:
        """Handle task handoff between agents"""
        from_agent = args.get("from_agent")
        to_agent = args.get("to_agent")
        task_context = args.get("context", {})
        
        await self._send_cognitive_step(
            cognitive_id, "AURA", "executing",
            f"Handing off task from {from_agent} to {to_agent}", 0.7
        )
        
        # Deactivate source agent if specified
        if from_agent:
            await self.agent_kernel.deactivate_agent(from_agent)
        
        # Activate target agent with context
        result = await self.agent_kernel.activate_agent(to_agent, task_context)
        
        return {
            "success": True,
            "message": f"Task successfully handed off to {to_agent}",
            "data": result
        }
    
    async def _send_cognitive_step(self, cognitive_id: str, agent_name: str, 
                                 step_type: str, description: str, progress: float):
        """Send a cognitive step event"""
        step_id = str(uuid.uuid4())
        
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
        
        await self.event_stream.broadcast_event(event)
        
        # Track step in cognitive process
        if cognitive_id in self.cognitive_processes:
            self.cognitive_processes[cognitive_id]["steps"].append({
                "step_id": step_id,
                "type": step_type,
                "description": description,
                "progress": progress,
                "timestamp": datetime.utcnow()
            })
    
    async def _interpret_voice_command(self, voice_input: str) -> Dict[str, Any]:
        """Use AI to interpret voice commands"""
        try:
            if self.ai_provider == "openai" and self.ai_client:
                response = await self.ai_client.chat.completions.create(
                    model=settings.GUARDIAN_AI_MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": """You are AURA, the Guardian AI for the SOVR Empire. 
                            Interpret voice commands and convert them into structured actions.
                            Respond with JSON containing: action, args, summary, confidence."""
                        },
                        {
                            "role": "user", 
                            "content": f"Voice command: {voice_input}"
                        }
                    ],
                    temperature=settings.GUARDIAN_AI_TEMPERATURE,
                    max_tokens=settings.GUARDIAN_AI_MAX_TOKENS
                )
                
                content = response.choices[0].message.content
                return json.loads(content)
                
            elif self.ai_provider == "anthropic" and self.ai_client:
                response = await self.ai_client.messages.create(
                    model="claude-3-sonnet-20240229",
                    max_tokens=settings.GUARDIAN_AI_MAX_TOKENS,
                    messages=[
                        {
                            "role": "user",
                            "content": f"""You are AURA, the Guardian AI for the SOVR Empire. 
                            Interpret this voice command and convert it into a structured action:
                            
                            Voice command: {voice_input}
                            
                            Respond with JSON containing: action, args, summary, confidence."""
                        }
                    ]
                )
                
                content = response.content[0].text
                return json.loads(content)
            
            else:
                # Simulation mode
                return {
                    "action": "SIMULATED_ACTION",
                    "args": {"original_input": voice_input},
                    "summary": f"Simulated interpretation of: {voice_input}",
                    "confidence": 0.85
                }
                
        except Exception as e:
            logger.error(f"Voice command interpretation error: {e}")
            return {
                "action": "ERROR",
                "args": {"error": str(e)},
                "summary": "Failed to interpret voice command",
                "confidence": 0.0
            }
    
    async def _generate_system_report(self, report_type: str) -> Dict[str, Any]:
        """Generate system reports using AI"""
        try:
            # Get current system state
            system_state = await self.system_state.get_full_state()
            
            if self.ai_provider in ["openai", "anthropic"] and self.ai_client:
                prompt = f"""As AURA, the Guardian AI, generate a comprehensive {report_type} report 
                based on the current system state. Be concise but thorough.
                
                Current System State:
                {json.dumps(system_state, default=str, indent=2)}
                
                Generate a structured report with key insights, recommendations, and status summary."""
                
                if self.ai_provider == "openai":
                    response = await self.ai_client.chat.completions.create(
                        model=settings.GUARDIAN_AI_MODEL,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.3,
                        max_tokens=1500
                    )
                    report_content = response.choices[0].message.content
                else:  # anthropic
                    response = await self.ai_client.messages.create(
                        model="claude-3-sonnet-20240229",
                        max_tokens=1500,
                        messages=[{"role": "user", "content": prompt}]
                    )
                    report_content = response.content[0].text
            else:
                # Simulation mode
                report_content = f"""SIMULATED {report_type.upper()} REPORT
                
                System Status: {system_state.get('system_status', 'UNKNOWN')}
                Active Services: {len(system_state.get('services', {}))}
                Active Agents: {len(system_state.get('agents', {}))}
                
                This is a simulated report generated without AI integration."""
            
            return {
                "type": report_type,
                "content": report_content,
                "generated_at": datetime.utcnow().isoformat(),
                "system_state_snapshot": system_state
            }
            
        except Exception as e:
            logger.error(f"Report generation error: {e}")
            return {
                "type": report_type,
                "content": f"Error generating report: {str(e)}",
                "generated_at": datetime.utcnow().isoformat(),
                "error": str(e)
            }
    
    async def _analyze_security_threat(self, threat_data: Dict) -> Dict[str, Any]:
        """Analyze security threats using AI"""
        try:
            if self.ai_provider in ["openai", "anthropic"] and self.ai_client:
                prompt = f"""As AURA, the Guardian AI security expert, analyze this potential security threat:
                
                Threat Data:
                {json.dumps(threat_data, default=str, indent=2)}
                
                Provide a structured analysis with:
                1. Threat classification
                2. Risk assessment (LOW/MEDIUM/HIGH/CRITICAL)
                3. Recommended immediate actions
                4. Long-term mitigation strategies
                
                Respond in JSON format."""
                
                if self.ai_provider == "openai":
                    response = await self.ai_client.chat.completions.create(
                        model=settings.GUARDIAN_AI_MODEL,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.2,
                        max_tokens=1000
                    )
                    analysis = json.loads(response.choices[0].message.content)
                else:  # anthropic
                    response = await self.ai_client.messages.create(
                        model="claude-3-sonnet-20240229",
                        max_tokens=1000,
                        messages=[{"role": "user", "content": prompt}]
                    )
                    analysis = json.loads(response.content[0].text)
            else:
                # Simulation mode
                analysis = {
                    "classification": "SIMULATED_THREAT",
                    "risk_level": "LOW",
                    "immediate_actions": ["Monitor situation", "Review logs"],
                    "mitigation_strategies": ["Implement additional monitoring"],
                    "confidence": 0.75
                }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Threat analysis error: {e}")
            return {
                "classification": "ANALYSIS_ERROR",
                "risk_level": "UNKNOWN",
                "error": str(e)
            }
    
    async def start_monitoring(self):
        """Start Guardian AI monitoring and background tasks"""
        self._monitoring = True
        logger.info("🛡️ Guardian AI monitoring started")
        
        # Start cognitive process cleanup task
        asyncio.create_task(self._cleanup_cognitive_processes())
        
        # Start system health monitoring
        asyncio.create_task(self._monitor_system_health())
        
        # Initial system status message
        await self.event_stream.send_chat_message(
            sender="AURA",
            message="🛡️ Guardian AI online. All systems monitored and protected."
        )
    
    async def _cleanup_cognitive_processes(self):
        """Clean up old cognitive processes"""
        while self._monitoring:
            try:
                current_time = time.time()
                expired_processes = []
                
                for cognitive_id, process in self.cognitive_processes.items():
                    if current_time - process["start_time"] > 3600:  # 1 hour
                        expired_processes.append(cognitive_id)
                
                for cognitive_id in expired_processes:
                    del self.cognitive_processes[cognitive_id]
                
                await asyncio.sleep(300)  # Check every 5 minutes
            except Exception as e:
                logger.error(f"Cognitive process cleanup error: {e}")
                await asyncio.sleep(60)
    
    async def _monitor_system_health(self):
        """Monitor overall system health"""
        while self._monitoring:
            try:
                # Check system health and generate alerts if needed
                health_status = await self.system_state.get_system_health()
                
                # Check for critical issues
                for service_name, health in health_status.get("services", {}).items():
                    if health.get("status") == "ERROR":
                        await self.event_stream.send_system_alert(
                            severity="high",
                            title=f"Service Error: {service_name}",
                            description=f"Service {service_name} is reporting errors",
                            service=service_name
                        )
                
                await asyncio.sleep(30)  # Check every 30 seconds
            except Exception as e:
                logger.error(f"System health monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def shutdown(self):
        """Shutdown Guardian AI"""
        self._monitoring = False
        
        # Send shutdown message
        await self.event_stream.send_chat_message(
            sender="AURA",
            message="🔄 Guardian AI shutting down. Systems transferring to standby mode."
        )
        
        logger.info("🔄 Guardian AI shutdown complete")
