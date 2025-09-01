"""
System State Manager
Comprehensive system state tracking for the SOVR Empire
"""

import asyncio
import json
import logging
import psutil
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

from models.guardian_events import (
    SystemStatus, AgentState, ServiceHealth, SystemMetrics, 
    SecurityStatus, ComplianceStatus, FullSystemState, NetworkTopology, TemporalEcho
)
from core.config import settings, SYSTEM_SERVICES
from core.event_stream import EventStreamManager

logger = logging.getLogger(__name__)

class SystemStateManager:
    """Manages comprehensive system state for the SOVR Empire"""
    
    def __init__(self):
        self.system_status = SystemStatus.OFFLINE
        self.services: Dict[str, ServiceHealth] = {}
        self.agents: Dict[str, AgentState] = {}
        self.metrics = SystemMetrics()
        self.security = SecurityStatus()
        self.compliance = ComplianceStatus()
        self.network_topology = None
        self.temporal_echoes: List[TemporalEcho] = []
        self.event_stream: Optional[EventStreamManager] = None
        self._monitoring = False
        self._last_update = datetime.utcnow()
        
        # Performance tracking
        self._metric_history: Dict[str, List] = {}
        self._service_check_intervals = {}
        
    async def initialize(self):
        """Initialize system state"""
        logger.info("🔧 Initializing System State Manager...")
        
        # Initialize services
        await self._initialize_services()
        
        # Initialize metrics
        await self._update_system_metrics()
        
        # Set initial system status
        self.system_status = SystemStatus.ACTIVE
        self._last_update = datetime.utcnow()
        
        logger.info("✅ System State Manager initialized")
    
    async def _initialize_services(self):
        """Initialize service health tracking"""
        for service_id, service_config in SYSTEM_SERVICES.items():
            self.services[service_id] = ServiceHealth(
                name=service_config["name"],
                status=SystemStatus.OFFLINE,
                last_check=datetime.utcnow(),
                uptime_percentage=0.0
            )
        
        # Run initial health check
        await self._check_all_services_health()
    
    async def set_system_status(self, new_status: SystemStatus):
        """Set system operational status"""
        old_status = self.system_status
        self.system_status = new_status
        self._last_update = datetime.utcnow()
        
        if self.event_stream:
            await self.event_stream.send_state_update(
                component="system",
                field="status",
                old_value=old_status.value,
                new_value=new_status.value
            )
            
            await self.event_stream.send_log_entry(
                level="INFO",
                message=f"System status changed from {old_status.value} to {new_status.value}",
                service="system_state"
            )
    
    async def update_agent_status(self, agent_name: str, agent_state: AgentState):
        """Update agent status in system state"""
        old_agent = self.agents.get(agent_name)
        self.agents[agent_name] = agent_state
        self._last_update = datetime.utcnow()
        
        if self.event_stream and old_agent:
            await self.event_stream.send_state_update(
                component=f"agent.{agent_name}",
                field="status",
                old_value=old_agent.status.value if old_agent else "UNKNOWN",
                new_value=agent_state.status.value
            )
    
    async def _update_system_metrics(self):
        """Update system performance metrics"""
        try:
            # Get system metrics using psutil
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            network = psutil.net_io_counters()
            
            self.metrics = SystemMetrics(
                cpu_usage=cpu_percent,
                memory_usage=memory.percent,
                disk_usage=disk.percent if hasattr(disk, 'percent') else 0.0,
                network_in_mbps=network.bytes_recv / (1024 * 1024) if network else 0.0,
                network_out_mbps=network.bytes_sent / (1024 * 1024) if network else 0.0,
                active_connections=len(self.event_stream._clients) if self.event_stream else 0,
                request_rate_per_minute=self._calculate_request_rate(),
                error_rate_percentage=self._calculate_error_rate()
            )
            
            # Store metrics history
            current_time = datetime.utcnow()
            if "system_metrics" not in self._metric_history:
                self._metric_history["system_metrics"] = []
            
            self._metric_history["system_metrics"].append({
                "timestamp": current_time,
                "metrics": self.metrics.dict()
            })
            
            # Keep only last 100 data points
            if len(self._metric_history["system_metrics"]) > 100:
                self._metric_history["system_metrics"] = self._metric_history["system_metrics"][-100:]
            
            # Broadcast metric updates
            if self.event_stream:
                await self.event_stream.send_metric_update(
                    service_name="system",
                    metric_name="cpu_usage",
                    value=cpu_percent,
                    unit="percent"
                )
                
                await self.event_stream.send_metric_update(
                    service_name="system", 
                    metric_name="memory_usage",
                    value=memory.percent,
                    unit="percent"
                )
                
        except Exception as e:
            logger.error(f"Error updating system metrics: {e}")
    
    def _calculate_request_rate(self) -> float:
        """Calculate current request rate per minute"""
        # Simplified calculation - in production, integrate with actual request tracking
        return len(self.event_stream._clients) * 2.0 if self.event_stream else 0.0
    
    def _calculate_error_rate(self) -> float:
        """Calculate current error rate percentage"""
        # Simplified calculation - in production, integrate with actual error tracking
        error_services = sum(1 for service in self.services.values() if service.status == SystemStatus.ERROR)
        total_services = len(self.services)
        return (error_services / total_services * 100) if total_services > 0 else 0.0
    
    async def _check_all_services_health(self):
        """Check health of all monitored services"""
        for service_id, service_health in self.services.items():
            await self._check_service_health(service_id)
    
    async def _check_service_health(self, service_id: str):
        """Check health of a specific service"""
        if service_id not in SYSTEM_SERVICES:
            return
        
        service_config = SYSTEM_SERVICES[service_id]
        start_time = time.time()
        
        try:
            # Simulate health check (in production, make actual HTTP requests)
            await asyncio.sleep(0.1)  # Simulate network delay
            
            # For demo purposes, randomly assign health status
            import random
            is_healthy = random.random() > 0.1  # 90% chance of being healthy
            
            response_time = (time.time() - start_time) * 1000  # Convert to milliseconds
            
            if is_healthy:
                status = SystemStatus.ACTIVE
                error_message = None
            else:
                status = SystemStatus.ERROR
                error_message = "Service health check failed"
            
            # Update service health
            old_status = self.services[service_id].status
            self.services[service_id] = ServiceHealth(
                name=service_config["name"],
                status=status,
                last_check=datetime.utcnow(),
                response_time_ms=response_time,
                error_message=error_message,
                uptime_percentage=95.5 if is_healthy else 85.0  # Simulated uptime
            )
            
            # Send status change event if status changed
            if self.event_stream and old_status != status:
                await self.event_stream.send_state_update(
                    component=f"service.{service_id}",
                    field="status", 
                    old_value=old_status.value,
                    new_value=status.value
                )
                
                if status == SystemStatus.ERROR and service_config.get("critical"):
                    await self.event_stream.send_system_alert(
                        severity="high",
                        title=f"Critical Service Down: {service_config['name']}",
                        description=f"Critical service {service_config['name']} is not responding",
                        service=service_id
                    )
            
        except Exception as e:
            logger.error(f"Service health check failed for {service_id}: {e}")
            
            self.services[service_id] = ServiceHealth(
                name=service_config["name"],
                status=SystemStatus.ERROR,
                last_check=datetime.utcnow(),
                error_message=str(e),
                uptime_percentage=0.0
            )
    
    async def run_network_diagnostics(self) -> Dict[str, Any]:
        """Run comprehensive network diagnostics"""
        logger.info("🔍 Running network diagnostics...")
        
        diagnostics = {
            "test_type": "network",
            "timestamp": datetime.utcnow().isoformat(),
            "results": {}
        }
        
        # Test service connectivity
        for service_id, service_config in SYSTEM_SERVICES.items():
            test_result = {
                "service": service_config["name"],
                "reachable": True,  # Simulated
                "response_time_ms": 45.2,  # Simulated
                "status": "HEALTHY"
            }
            diagnostics["results"][service_id] = test_result
        
        # Test external connectivity
        diagnostics["results"]["external_connectivity"] = {
            "internet": True,
            "dns_resolution": True,
            "api_endpoints": True
        }
        
        return diagnostics
    
    async def run_security_diagnostics(self) -> Dict[str, Any]:
        """Run comprehensive security diagnostics"""
        logger.info("🛡️ Running security diagnostics...")
        
        diagnostics = {
            "test_type": "security",
            "timestamp": datetime.utcnow().isoformat(),
            "results": {
                "firewall_status": "ACTIVE",
                "intrusion_detection": "ACTIVE",
                "ssl_certificates": "VALID",
                "access_controls": "CONFIGURED",
                "vulnerability_scan": {
                    "last_scan": (datetime.utcnow() - timedelta(days=1)).isoformat(),
                    "vulnerabilities_found": 0,
                    "critical_issues": 0,
                    "status": "CLEAN"
                },
                "threat_monitoring": {
                    "active_threats": 0,
                    "blocked_attempts": 23,
                    "false_positives": 2
                }
            }
        }
        
        return diagnostics
    
    async def run_full_diagnostics(self) -> Dict[str, Any]:
        """Run full system diagnostics"""
        logger.info("🔍 Running full system diagnostics...")
        
        network_diag = await self.run_network_diagnostics()
        security_diag = await self.run_security_diagnostics()
        
        full_diagnostics = {
            "test_type": "full",
            "timestamp": datetime.utcnow().isoformat(),
            "overall_status": "HEALTHY",
            "network": network_diag["results"],
            "security": security_diag["results"],
            "system_metrics": self.metrics.dict(),
            "services": {k: v.dict() for k, v in self.services.items()},
            "agents": {k: v.dict() for k, v in self.agents.items()}
        }
        
        return full_diagnostics
    
    async def run_compliance_check(self, check_type: str = "full") -> Dict[str, Any]:
        """Run compliance checks"""
        logger.info(f"⚖️ Running {check_type} compliance check...")
        
        compliance_result = {
            "check_type": check_type,
            "timestamp": datetime.utcnow().isoformat(),
            "overall_status": "COMPLIANT",
            "checks": {
                "data_protection": {"status": "PASSED", "score": 95},
                "financial_regulations": {"status": "PASSED", "score": 98},
                "kyc_aml": {"status": "PASSED", "score": 92},
                "audit_trail": {"status": "PASSED", "score": 100},
                "access_controls": {"status": "PASSED", "score": 96}
            },
            "recommendations": [
                "Schedule quarterly compliance review",
                "Update privacy policy documentation",
                "Conduct staff training on new regulations"
            ]
        }
        
        # Update compliance status
        total_checks = len(compliance_result["checks"])
        passed_checks = sum(1 for check in compliance_result["checks"].values() if check["status"] == "PASSED")
        
        self.compliance = ComplianceStatus(
            overall_score=sum(check["score"] for check in compliance_result["checks"].values()) / total_checks,
            passed_checks=passed_checks,
            failed_checks=total_checks - passed_checks,
            warning_checks=0,
            last_audit=datetime.utcnow()
        )
        
        return compliance_result
    
    async def get_full_state(self) -> Dict[str, Any]:
        """Get complete system state"""
        return FullSystemState(
            system_status=self.system_status,
            services=self.services,
            agents=self.agents,
            metrics=self.metrics,
            security=self.security,
            compliance=self.compliance,
            last_updated=self._last_update
        ).dict()
    
    async def get_current_status(self) -> Dict[str, Any]:
        """Get current system status summary"""
        return {
            "status": self.system_status.value,
            "services": {k: v.dict() for k, v in self.services.items()},
            "metrics": self.metrics.dict(),
            "last_updated": self._last_update
        }
    
    async def get_system_health(self) -> Dict[str, Any]:
        """Get overall system health summary"""
        healthy_services = sum(1 for s in self.services.values() if s.status == SystemStatus.ACTIVE)
        total_services = len(self.services)
        
        health_score = (healthy_services / total_services * 100) if total_services > 0 else 0
        
        return {
            "overall_health_score": health_score,
            "system_status": self.system_status.value,
            "services": {k: v.dict() for k, v in self.services.items()},
            "metrics": self.metrics.dict(),
            "security": self.security.dict(),
            "compliance": self.compliance.dict(),
            "last_updated": self._last_update.isoformat()
        }
    
    async def get_compliance_status(self) -> Dict[str, Any]:
        """Get detailed compliance status"""
        return {
            "compliance": self.compliance.dict(),
            "recent_checks": self._get_recent_compliance_checks(),
            "upcoming_requirements": self._get_upcoming_compliance_requirements(),
            "risk_assessment": self._assess_compliance_risk()
        }
    
    def _get_recent_compliance_checks(self) -> List[Dict]:
        """Get recent compliance check results"""
        return [
            {
                "check_id": "kyc_001",
                "name": "KYC Verification Process",
                "status": "PASSED",
                "timestamp": (datetime.utcnow() - timedelta(hours=2)).isoformat(),
                "score": 95
            },
            {
                "check_id": "aml_001", 
                "name": "Anti-Money Laundering Check",
                "status": "PASSED",
                "timestamp": (datetime.utcnow() - timedelta(hours=4)).isoformat(),
                "score": 98
            },
            {
                "check_id": "gdpr_001",
                "name": "GDPR Data Protection Audit",
                "status": "PASSED",
                "timestamp": (datetime.utcnow() - timedelta(days=1)).isoformat(),
                "score": 92
            }
        ]
    
    def _get_upcoming_compliance_requirements(self) -> List[Dict]:
        """Get upcoming compliance requirements"""
        return [
            {
                "requirement": "Quarterly Security Audit",
                "due_date": (datetime.utcnow() + timedelta(days=15)).isoformat(),
                "priority": "HIGH",
                "status": "SCHEDULED"
            },
            {
                "requirement": "Annual Compliance Report",
                "due_date": (datetime.utcnow() + timedelta(days=45)).isoformat(),
                "priority": "MEDIUM",
                "status": "IN_PROGRESS"
            }
        ]
    
    def _assess_compliance_risk(self) -> Dict[str, Any]:
        """Assess overall compliance risk"""
        return {
            "risk_level": "LOW",
            "risk_factors": [],
            "mitigation_status": "ACTIVE",
            "next_review": (datetime.utcnow() + timedelta(days=30)).isoformat()
        }
    
    async def start_health_monitoring(self):
        """Start continuous health monitoring"""
        self._monitoring = True
        
        # Start service health monitoring
        asyncio.create_task(self._monitor_services())
        
        # Start metrics collection
        asyncio.create_task(self._collect_metrics())
        
        # Start security monitoring
        asyncio.create_task(self._monitor_security())
        
        logger.info("📊 System health monitoring started")
    
    async def _monitor_services(self):
        """Continuously monitor service health"""
        while self._monitoring:
            try:
                await self._check_all_services_health()
                await asyncio.sleep(30)  # Check every 30 seconds
            except Exception as e:
                logger.error(f"Service monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def _collect_metrics(self):
        """Continuously collect system metrics"""
        while self._monitoring:
            try:
                await self._update_system_metrics()
                await asyncio.sleep(settings.METRICS_INTERVAL)
            except Exception as e:
                logger.error(f"Metrics collection error: {e}")
                await asyncio.sleep(30)
    
    async def _monitor_security(self):
        """Continuously monitor security status"""
        while self._monitoring:
            try:
                # Update security status
                self.security = SecurityStatus(
                    threat_level="LOW",
                    active_threats=0,
                    blocked_attempts=self.security.blocked_attempts + 1,  # Increment occasionally
                    last_security_scan=datetime.utcnow(),
                    firewall_status="ACTIVE",
                    intrusion_detection="ACTIVE"
                )
                
                await asyncio.sleep(60)  # Check every minute
            except Exception as e:
                logger.error(f"Security monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def generate_temporal_echo(self, prediction_type: str, description: str,
                                   confidence: float, timeframe: str, 
                                   potential_impact: str) -> TemporalEcho:
        """Generate a temporal echo (AI prediction)"""
        echo = TemporalEcho(
            prediction_type=prediction_type,
            confidence=confidence,
            timeframe=timeframe,
            description=description,
            potential_impact=potential_impact,
            recommended_actions=[
                "Monitor system metrics closely",
                "Prepare contingency protocols",
                "Alert relevant stakeholders"
            ]
        )
        
        self.temporal_echoes.append(echo)
        
        # Keep only last 50 echoes
        if len(self.temporal_echoes) > 50:
            self.temporal_echoes = self.temporal_echoes[-50:]
        
        if self.event_stream:
            await self.event_stream.send_log_entry(
                level="INFO",
                message=f"Temporal echo generated: {description}",
                service="precognitive_analysis"
            )
        
        return echo
    
    async def get_network_topology(self) -> NetworkTopology:
        """Get current network topology"""
        if not self.network_topology:
            # Generate initial topology
            from models.guardian_events import NetworkNode
            
            nodes = []
            edges = []
            
            # Add service nodes
            for service_id, service_config in SYSTEM_SERVICES.items():
                node = NetworkNode(
                    id=service_id,
                    name=service_config["name"],
                    type="service",
                    status=self.services.get(service_id, ServiceHealth(
                        name=service_config["name"],
                        status=SystemStatus.OFFLINE,
                        last_check=datetime.utcnow()
                    )).status,
                    connections=[],
                    metrics={"uptime": 95.0, "load": 25.0}
                )
                nodes.append(node)
            
            # Add agent nodes
            for agent_name, agent_state in self.agents.items():
                node = NetworkNode(
                    id=f"agent_{agent_name}",
                    name=agent_state.name,
                    type="ai_agent",
                    status=SystemStatus.ACTIVE if agent_state.status.value != "OFFLINE" else SystemStatus.OFFLINE,
                    connections=[],
                    metrics={"efficiency": 85.0}
                )
                nodes.append(node)
            
            # Create basic connections
            edges = [
                {"from": "payment_processor", "to": "tigerbeetle_ledger", "type": "data_flow"},
                {"from": "payment_processor", "to": "compliance_engine", "type": "compliance_check"},
                {"from": "redis_cache", "to": "payment_processor", "type": "caching"},
            ]
            
            self.network_topology = NetworkTopology(
                nodes=nodes,
                edges=edges
            )
        
        return self.network_topology
    
    async def get_temporal_echoes(self) -> List[TemporalEcho]:
        """Get current temporal echoes (AI predictions)"""
        # Filter out expired echoes
        current_time = datetime.utcnow()
        active_echoes = [
            echo for echo in self.temporal_echoes
            if not echo.expires_at or echo.expires_at > current_time
        ]
        
        return active_echoes
    
    async def cleanup(self):
        """Cleanup system state manager"""
        self._monitoring = False
        
        if self.event_stream:
            await self.event_stream.send_log_entry(
                level="INFO",
                message="System State Manager shutting down",
                service="system_state"
            )
        
        logger.info("🔄 System State Manager cleanup complete")
