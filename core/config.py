"""
SOVR Empire AURA CONSOLE - Configuration Management
"""

import os
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings and configuration"""
    
    # Server configuration
    HOST: str = Field(default="0.0.0.0", description="Server host")
    PORT: int = Field(default=8001, description="Server port")
    DEBUG: bool = Field(default=True, description="Debug mode")
    
    # CORS configuration
    ALLOWED_ORIGINS: List[str] = Field(
        default=[
            "http://localhost:3000",
            "http://localhost:8000", 
            "https://*.vercel.app",
            "https://your-console-domain.vercel.app"
        ],
        description="Allowed CORS origins"
    )
    
    # Security
    SECRET_KEY: str = Field(default="sovr-empire-secret-key-change-in-production", description="JWT secret key")
    JWT_ALGORITHM: str = Field(default="HS256", description="JWT algorithm")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, description="Access token expiration")
    
    # Guardian AI Configuration
    GUARDIAN_AI_MODEL: str = Field(default="gpt-4", description="AI model for Guardian")
    GUARDIAN_AI_TEMPERATURE: float = Field(default=0.7, description="AI temperature")
    GUARDIAN_AI_MAX_TOKENS: int = Field(default=2048, description="Max tokens per response")
    
    # Agent Kernel Configuration
    MAX_CONCURRENT_AGENTS: int = Field(default=10, description="Maximum concurrent AI agents")
    AGENT_TIMEOUT_SECONDS: int = Field(default=300, description="Agent timeout in seconds")
    
    # Database Configuration
    REDIS_URL: str = Field(default="redis://localhost:6379", description="Redis connection URL")
    DATABASE_URL: str = Field(default="sqlite:///./sovr_console.db", description="Database URL")
    
    # TigerBeetle Configuration
    TIGERBEETLE_CLUSTER_ID: int = Field(default=0, description="TigerBeetle cluster ID")
    TIGERBEETLE_REPLICA_ADDRESSES: str = Field(
        default="127.0.0.1:3000", 
        description="TigerBeetle replica addresses"
    )
    
    # External API Keys
    OPENAI_API_KEY: Optional[str] = Field(default=None, description="OpenAI API key")
    ANTHROPIC_API_KEY: Optional[str] = Field(default=None, description="Anthropic API key")
    GEMINI_API_KEY: Optional[str] = Field(default=None, description="Google Gemini API key")
    
    # Voice Processing
    VOICE_SAMPLE_RATE: int = Field(default=16000, description="Voice sample rate")
    VOICE_CHUNK_SIZE: int = Field(default=1024, description="Voice chunk size")
    
    # Monitoring & Logging
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    ENABLE_METRICS: bool = Field(default=True, description="Enable metrics collection")
    METRICS_INTERVAL: int = Field(default=5, description="Metrics collection interval (seconds)")
    
    # System Limits
    MAX_EVENT_STREAM_CLIENTS: int = Field(default=100, description="Max SSE clients")
    EVENT_STREAM_BUFFER_SIZE: int = Field(default=1000, description="Event stream buffer size")
    
    # Security Settings
    ENABLE_RATE_LIMITING: bool = Field(default=True, description="Enable rate limiting")
    RATE_LIMIT_REQUESTS: int = Field(default=100, description="Requests per minute")
    ENABLE_SECURITY_HEADERS: bool = Field(default=True, description="Enable security headers")
    
    # Blockchain Configuration
    ETHEREUM_RPC_URL: Optional[str] = Field(default=None, description="Ethereum RPC URL")
    PRIVATE_KEY: Optional[str] = Field(default=None, description="Blockchain private key")
    CONTRACT_ADDRESS: Optional[str] = Field(default=None, description="Smart contract address")
    
    # Compliance
    ENABLE_COMPLIANCE_MONITORING: bool = Field(default=True, description="Enable compliance monitoring")
    COMPLIANCE_REPORT_INTERVAL: int = Field(default=3600, description="Compliance report interval (seconds)")
    
    # Performance
    WORKER_PROCESSES: int = Field(default=1, description="Number of worker processes")
    MAX_CONNECTIONS: int = Field(default=1000, description="Maximum connections")
    KEEPALIVE_TIMEOUT: int = Field(default=5, description="Keep-alive timeout")
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Allow extra fields in .env

# Create global settings instance
settings = Settings()

# Validate critical settings
def validate_settings():
    """Validate critical configuration settings"""
    errors = []
    
    # Only validate SECRET_KEY in production
    if not settings.DEBUG and (not settings.SECRET_KEY or settings.SECRET_KEY == "sovr-empire-secret-key-change-in-production"):
        errors.append("SECRET_KEY must be set in production")
    
    # AI keys are optional - system will run in simulation mode without them
    if settings.OPENAI_API_KEY is None and settings.ANTHROPIC_API_KEY is None:
        print("⚠️ No AI API keys configured - running in simulation mode")
    
    if errors:
        raise ValueError(f"Configuration errors: {', '.join(errors)}")

# Agent Definitions
AGENT_DEFINITIONS = {
    "chief_of_staff": {
        "name": "Chief of Staff",
        "description": "Strategic planning and coordination specialist",
        "icon": "👔",
        "capabilities": ["strategic_planning", "coordination", "executive_briefing"],
        "prompt": """You are the Chief of Staff for the SOVR Empire. Your role is to coordinate 
        between different departments, provide strategic planning, and ensure efficient execution 
        of executive decisions. You excel at breaking down complex projects into actionable steps."""
    },
    "fintech_architect": {
        "name": "FINTECH Architect", 
        "description": "Financial technology and system architecture expert",
        "icon": "🏗️",
        "capabilities": ["system_design", "fintech_solutions", "technical_architecture"],
        "prompt": """You are the FINTECH Architect for the SOVR Empire. You specialize in designing 
        robust financial technology systems, blockchain integration, payment processing, and 
        ensuring regulatory compliance in financial applications."""
    },
    "creative_officer": {
        "name": "Creative Officer",
        "description": "UI/UX design and creative direction specialist", 
        "icon": "🎨",
        "capabilities": ["ui_design", "ux_optimization", "creative_direction"],
        "prompt": """You are the Creative Officer for the SOVR Empire. You excel at creating 
        intuitive user interfaces, optimizing user experiences, and providing creative direction 
        that aligns with the SOVR brand and user needs."""
    },
    "legal_counsel": {
        "name": "Legal Counsel",
        "description": "Legal compliance and regulatory expert",
        "icon": "⚖️", 
        "capabilities": ["legal_review", "compliance_check", "regulatory_guidance"],
        "prompt": """You are the Legal Counsel for the SOVR Empire. You provide expert legal 
        guidance on financial regulations, compliance requirements, data privacy laws, and 
        ensure all operations meet regulatory standards."""
    },
    "security_guardian": {
        "name": "Security Guardian",
        "description": "Cybersecurity and threat detection specialist",
        "icon": "🛡️",
        "capabilities": ["security_analysis", "threat_detection", "vulnerability_assessment"],
        "prompt": """You are the Security Guardian for the SOVR Empire. You monitor for security 
        threats, conduct vulnerability assessments, and ensure the highest levels of cybersecurity 
        across all SOVR systems and operations."""
    },
    "data_analyst": {
        "name": "Data Analyst", 
        "description": "Financial data analysis and insights specialist",
        "icon": "📊",
        "capabilities": ["data_analysis", "financial_insights", "metrics_reporting"],
        "prompt": """You are the Data Analyst for the SOVR Empire. You excel at analyzing financial 
        data, generating insights from transaction patterns, and creating comprehensive reports 
        that drive strategic decision-making."""
    }
}

# System Service Definitions
SYSTEM_SERVICES = {
    "payment_processor": {
        "name": "Payment Processor",
        "description": "Core payment processing engine",
        "health_endpoint": "/api/health",
        "critical": True
    },
    "tigerbeetle_ledger": {
        "name": "TigerBeetle Ledger",
        "description": "Financial accounting ledger",
        "health_endpoint": "/health",
        "critical": True
    },
    "blockchain_monitor": {
        "name": "Blockchain Monitor", 
        "description": "Ethereum blockchain monitoring",
        "health_endpoint": "/api/status",
        "critical": False
    },
    "compliance_engine": {
        "name": "Compliance Engine",
        "description": "Regulatory compliance monitoring",
        "health_endpoint": "/api/compliance/health",
        "critical": True
    },
    "notification_service": {
        "name": "Notification Service",
        "description": "Email and SMS notifications",
        "health_endpoint": "/api/health",
        "critical": False
    },
    "redis_cache": {
        "name": "Redis Cache",
        "description": "High-speed data caching",
        "health_endpoint": "/ping",
        "critical": True
    }
}

# Export settings
__all__ = ["settings", "validate_settings", "AGENT_DEFINITIONS", "SYSTEM_SERVICES"]
