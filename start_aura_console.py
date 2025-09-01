#!/usr/bin/env python3
"""
SOVR Empire AURA CONSOLE Startup Script
Comprehensive startup script for the AURA CONSOLE backend system
"""

import asyncio
import logging
import os
import sys
import subprocess
import time
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('aura_console.log')
    ]
)
logger = logging.getLogger(__name__)

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 10):
        logger.error("Python 3.10 or higher is required")
        sys.exit(1)
    logger.info(f"Python version: {sys.version}")

def check_environment_file():
    """Check if .env file exists"""
    env_file = Path(".env")
    example_env = Path(".env.example")
    
    if not env_file.exists():
        if example_env.exists():
            logger.warning("⚠️ .env file not found. Creating from .env.example...")
            example_env.rename(env_file)
            logger.info("📝 Please update .env file with your actual configuration values")
        else:
            logger.error("❌ No .env file found and no .env.example to copy from")
            sys.exit(1)
    else:
        logger.info("✅ Environment file found")

def install_dependencies():
    """Install required dependencies"""
    logger.info("📦 Installing dependencies...")
    try:
        subprocess.run([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ], check=True, capture_output=True, text=True)
        logger.info("✅ Dependencies installed successfully")
    except subprocess.CalledProcessError as e:
        logger.error(f"❌ Failed to install dependencies: {e}")
        logger.error(f"Error output: {e.stderr}")
        sys.exit(1)

def check_required_services():
    """Check if required external services are available"""
    services_to_check = [
        ("Redis", "localhost", 6379),
    ]
    
    for service_name, host, port in services_to_check:
        try:
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((host, port))
            sock.close()
            
            if result == 0:
                logger.info(f"✅ {service_name} is available at {host}:{port}")
            else:
                logger.warning(f"⚠️ {service_name} is not available at {host}:{port}")
        except Exception as e:
            logger.warning(f"⚠️ Could not check {service_name}: {e}")

def create_directories():
    """Create necessary directories"""
    directories = [
        "data",
        "logs", 
        "temp",
        "models",
        "core",
        "services"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
    
    logger.info("✅ Required directories created")

def validate_configuration():
    """Validate configuration settings"""
    try:
        from core.config import settings, validate_settings
        validate_settings()
        logger.info("✅ Configuration validation passed")
    except Exception as e:
        logger.error(f"❌ Configuration validation failed: {e}")
        logger.error("Please check your .env file and ensure all required values are set")
        sys.exit(1)

def start_server():
    """Start the AURA CONSOLE backend server"""
    logger.info("🚀 Starting SOVR Empire AURA CONSOLE Backend...")
    
    try:
        import uvicorn
        from core.config import settings
        
        uvicorn.run(
            "main:app",
            host=settings.HOST,
            port=settings.PORT,
            reload=settings.DEBUG,
            log_level=settings.LOG_LEVEL.lower(),
            access_log=True,
            loop="asyncio"
        )
    except KeyboardInterrupt:
        logger.info("🔄 Shutting down AURA CONSOLE Backend...")
    except Exception as e:
        logger.error(f"❌ Server startup failed: {e}")
        sys.exit(1)

def main():
    """Main startup function"""
    print("=" * 60)
    print("🛡️  SOVR Empire AURA CONSOLE Backend")
    print("    Guardian AI Command & Control System")
    print("=" * 60)
    
    try:
        # Pre-flight checks
        logger.info("🔍 Running pre-flight checks...")
        check_python_version()
        check_environment_file()
        create_directories()
        
        # Install dependencies
        install_dependencies()
        
        # Validate configuration
        validate_configuration()
        
        # Check external services
        check_required_services()
        
        logger.info("✅ All pre-flight checks passed")
        print("\n" + "=" * 60)
        print("🚀 AURA CONSOLE Backend is starting...")
        print("📊 Dashboard will be available at:")
        print("   - Backend API: http://localhost:8001")
        print("   - Health Check: http://localhost:8001/health")
        print("   - API Docs: http://localhost:8001/docs")
        print("=" * 60 + "\n")
        
        # Start the server
        start_server()
        
    except Exception as e:
        logger.error(f"❌ Startup failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
