"""
Guardian Event Models and Command Definitions
Defines the event structures and command types for the AURA CONSOLE
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field

class EventType(str, Enum):
    """Types of events that can be streamed to the frontend"""
    CONNECTION_ESTABLISHED = "connection_established"
    FULL_STATE_SYNC = "full_state_sync"
    STATE_UPDATE = "state_update"
    METRIC_UPDATE = "metric_update"
    LOG_ENTRY = "log_entry"
    CHAT_MESSAGE = "chat_message"
    COGNITIVE_STEP = "cognitive_step"
    AGENT_STATUS_CHANGE = "agent_status_change"
    SYSTEM_ALERT = "system_alert"
    SECURITY_EVENT = "security_event"
    COMPLIANCE_UPDATE = "compliance_update"
    VOICE_DATA = "voice_data"
    COMMAND_EXECUTED = "command_executed"

class LogLevel(str, Enum):
    """Log levels for system events"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

class SystemStatus(str, Enum):
    """System operational status"""
    ACTIVE = "ACTIVE"
    STANDBY = "STANDBY"
    MAINTENANCE = "MAINTENANCE"
    ERROR = "ERROR"
    OFFLINE = "OFFLINE"

class AgentStatus(str, Enum):
    """AI Agent status states"""
    OFFLINE = "OFFLINE"
    IDLE = "IDLE"
    LISTENING = "LISTENING"
    PROCESSING = "PROCESSING"
    SPEAKING = "SPEAKING"
    ERROR = "ERROR"

class GuardianCommand(str, Enum):
    """Commands that can be sent to the Guardian AI"""
    SET_SYSTEM_STATUS = "SET_SYSTEM_STATUS"
    ACTIVATE_AGENT = "ACTIVATE_AGENT"
    DEACTIVATE_AGENT = "DEACTIVATE_AGENT"
    RUN_DIAGNOSTICS = "RUN_DIAGNOSTICS"
    EMERGENCY_SHUTDOWN = "EMERGENCY_SHUTDOWN"
    RESET_SYSTEM = "RESET_SYSTEM"
    UPDATE_SECURITY_LEVEL = "UPDATE_SECURITY_LEVEL"
    GENERATE_REPORT = "GENERATE_REPORT"
    PROCESS_VOICE_COMMAND = "PROCESS_VOICE_COMMAND"
    HANDOFF_TASK = "HANDOFF_TASK"
    CREATE_DOCUMENT = "CREATE_DOCUMENT"
    UPDATE_DOCUMENT = "UPDATE_DOCUMENT"
    ANALYZE_THREAT = "ANALYZE_THREAT"
    COMPLIANCE_CHECK = "COMPLIANCE_CHECK"

# Event Payload Models
class LogEntryPayload(BaseModel):
    level: LogLevel
    message: str
    service: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = None

class ChatMessagePayload(BaseModel):
    sender: str
    message: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    agent_id: Optional[str] = None
    user_id: Optional[str] = None

class CognitiveStepPayload(BaseModel):
    step_id: str
    agent_name: str
    step_type: str  # "analyzing", "planning", "executing", "reflecting"
    description: str
    progress: float = Field(ge=0.0, le=1.0)
    metadata: Optional[Dict[str, Any]] = None

class AgentStatusPayload(BaseModel):
    agent_name: str
    status: AgentStatus
    previous_status: Optional[AgentStatus] = None
    task_description: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class SystemAlertPayload(BaseModel):
    alert_id: str
    severity: str  # "low", "medium", "high", "critical"
    title: str
    description: str
    service: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    auto_resolve: bool = False

class SecurityEventPayload(BaseModel):
    event_id: str
    event_type: str  # "intrusion_attempt", "anomalous_access", "ddos_detected", etc.
    severity: str
    source_ip: Optional[str] = None
    affected_service: Optional[str] = None
    description: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    mitigation_status: str = "pending"  # "pending", "mitigated", "investigating"

class MetricUpdatePayload(BaseModel):
    service_name: str
    metric_name: str
    value: float
    unit: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    tags: Optional[Dict[str, str]] = None

class StateUpdatePayload(BaseModel):
    component: str
    field: str
    old_value: Any
    new_value: Any
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class ComplianceUpdatePayload(BaseModel):
    check_id: str
    check_name: str
    status: str  # "passed", "failed", "warning", "pending"
    details: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    remediation: Optional[str] = None

class VoiceDataPayload(BaseModel):
    client_id: str
    data_type: str  # "audio_chunk", "transcription", "synthesis_complete"
    data: Any
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class CommandExecutedPayload(BaseModel):
    command_id: str
    command: GuardianCommand
    args: Dict[str, Any]
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None
    execution_time_ms: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# Main Event Model
class GuardianEvent(BaseModel):
    """Main event model for all Guardian events"""
    type: EventType
    payload: Union[
        LogEntryPayload,
        ChatMessagePayload, 
        CognitiveStepPayload,
        AgentStatusPayload,
        SystemAlertPayload,
        SecurityEventPayload,
        MetricUpdatePayload,
        StateUpdatePayload,
        ComplianceUpdatePayload,
        VoiceDataPayload,
        CommandExecutedPayload,
        Dict[str, Any]  # Fallback for generic payloads
    ]
    event_id: str = Field(default_factory=lambda: str(__import__('uuid').uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# System State Models
class ServiceHealth(BaseModel):
    name: str
    status: SystemStatus
    last_check: datetime
    response_time_ms: Optional[float] = None
    error_message: Optional[str] = None
    uptime_percentage: float = 100.0

class SystemMetrics(BaseModel):
    cpu_usage: float = Field(default=0.0, ge=0.0, le=100.0)
    memory_usage: float = Field(default=0.0, ge=0.0, le=100.0)
    disk_usage: float = Field(default=0.0, ge=0.0, le=100.0)
    network_in_mbps: float = 0.0
    network_out_mbps: float = 0.0
    active_connections: int = 0
    request_rate_per_minute: float = 0.0
    error_rate_percentage: float = 0.0

class AgentState(BaseModel):
    name: str
    status: AgentStatus
    agent_id: Optional[str] = None
    current_task: Optional[str] = None
    last_activity: datetime = Field(default_factory=datetime.utcnow)
    session_duration_seconds: int = 0
    capabilities: List[str] = Field(default_factory=list)

class SecurityStatus(BaseModel):
    threat_level: str = "LOW"  # "LOW", "MEDIUM", "HIGH", "CRITICAL"
    active_threats: int = 0
    blocked_attempts: int = 0
    last_security_scan: Optional[datetime] = None
    firewall_status: str = "ACTIVE"
    intrusion_detection: str = "ACTIVE"

class ComplianceStatus(BaseModel):
    overall_score: float = Field(ge=0.0, le=100.0, default=100.0)
    passed_checks: int = 0
    failed_checks: int = 0
    warning_checks: int = 0
    last_audit: Optional[datetime] = None
    next_audit: Optional[datetime] = None

class FullSystemState(BaseModel):
    """Complete system state for full_state_sync events"""
    system_status: SystemStatus = SystemStatus.ACTIVE
    services: Dict[str, ServiceHealth] = Field(default_factory=dict)
    agents: Dict[str, AgentState] = Field(default_factory=dict)
    metrics: SystemMetrics = Field(default_factory=SystemMetrics)
    security: SecurityStatus = Field(default_factory=SecurityStatus)
    compliance: ComplianceStatus = Field(default_factory=ComplianceStatus)
    last_updated: datetime = Field(default_factory=datetime.utcnow)

# Command Processing Models
class CommandContext(BaseModel):
    """Context for command execution"""
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    permissions: List[str] = Field(default_factory=list)
    environment: str = "production"  # "development", "staging", "production"

class CommandResult(BaseModel):
    """Result of command execution"""
    success: bool
    message: str
    data: Optional[Any] = None
    events_generated: List[GuardianEvent] = Field(default_factory=list)
    execution_time_ms: float = 0.0

# Network Topology Models
class NetworkNode(BaseModel):
    id: str
    name: str
    type: str  # "service", "database", "external_api", "user_interface"
    status: SystemStatus
    connections: List[str] = Field(default_factory=list)
    metrics: Dict[str, float] = Field(default_factory=dict)

class NetworkTopology(BaseModel):
    nodes: List[NetworkNode]
    edges: List[Dict[str, str]]  # {"from": "node_id", "to": "node_id", "type": "connection_type"}
    last_updated: datetime = Field(default_factory=datetime.utcnow)

# Temporal Analysis Models (Precognitive Analysis)
class TemporalEcho(BaseModel):
    """AI-generated prediction of potential future events"""
    echo_id: str = Field(default_factory=lambda: str(__import__('uuid').uuid4()))
    prediction_type: str  # "threat", "opportunity", "system_failure", "market_shift"
    confidence: float = Field(ge=0.0, le=1.0)
    timeframe: str  # "immediate", "short_term", "medium_term", "long_term"
    description: str
    potential_impact: str  # "low", "medium", "high", "critical"
    recommended_actions: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
