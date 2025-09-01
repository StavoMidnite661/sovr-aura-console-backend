# SOVR Empire AURA CONSOLE Backend - PowerShell Startup Script
# Windows PowerShell script to start the AURA CONSOLE backend

param(
    [switch]$Production,
    [switch]$Docker,
    [string]$Port = "8001",
    [string]$Host = "0.0.0.0"
)

# Colors for output
$Green = "`e[32m"
$Red = "`e[31m"
$Yellow = "`e[33m"
$Blue = "`e[34m"
$Reset = "`e[0m"

function Write-ColorOutput {
    param($Message, $Color)
    Write-Host "$Color$Message$Reset"
}

function Show-Header {
    Write-Host "=" * 60
    Write-ColorOutput "🛡️  SOVR Empire AURA CONSOLE Backend" $Blue
    Write-ColorOutput "    Guardian AI Command & Control System" $Blue
    Write-Host "=" * 60
}

function Test-PythonVersion {
    Write-ColorOutput "🔍 Checking Python version..." $Blue
    
    try {
        $pythonVersion = python --version 2>&1
        if ($pythonVersion -match "Python (\d+)\.(\d+)") {
            $major = [int]$matches[1]
            $minor = [int]$matches[2]
            
            if ($major -ge 3 -and $minor -ge 11) {
                Write-ColorOutput "✅ Python version: $pythonVersion" $Green
                return $true
            } else {
                Write-ColorOutput "❌ Python 3.11 or higher is required. Found: $pythonVersion" $Red
                return $false
            }
        } else {
            Write-ColorOutput "❌ Could not determine Python version" $Red
            return $false
        }
    } catch {
        Write-ColorOutput "❌ Python not found. Please install Python 3.11 or higher" $Red
        return $false
    }
}

function Test-EnvironmentFile {
    Write-ColorOutput "🔍 Checking environment configuration..." $Blue
    
    if (-not (Test-Path ".env")) {
        if (Test-Path ".env.example") {
            Write-ColorOutput "⚠️ .env file not found. Creating from .env.example..." $Yellow
            Copy-Item ".env.example" ".env"
            Write-ColorOutput "📝 Please update .env file with your actual configuration values" $Yellow
        } else {
            Write-ColorOutput "❌ No .env file found and no .env.example to copy from" $Red
            return $false
        }
    } else {
        Write-ColorOutput "✅ Environment file found" $Green
    }
    return $true
}

function Install-Dependencies {
    Write-ColorOutput "📦 Installing Python dependencies..." $Blue
    
    try {
        $result = python -m pip install -r requirements.txt 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-ColorOutput "✅ Dependencies installed successfully" $Green
            return $true
        } else {
            Write-ColorOutput "❌ Failed to install dependencies: $result" $Red
            return $false
        }
    } catch {
        Write-ColorOutput "❌ Error installing dependencies: $_" $Red
        return $false
    }
}

function Test-RequiredServices {
    Write-ColorOutput "🔍 Checking required services..." $Blue
    
    # Check Redis
    try {
        $tcpClient = New-Object System.Net.Sockets.TcpClient
        $tcpClient.ConnectAsync("localhost", 6379).Wait(5000)
        if ($tcpClient.Connected) {
            Write-ColorOutput "✅ Redis is available at localhost:6379" $Green
            $tcpClient.Close()
        } else {
            Write-ColorOutput "⚠️ Redis is not available at localhost:6379" $Yellow
        }
    } catch {
        Write-ColorOutput "⚠️ Could not check Redis connection" $Yellow
    }
}

function New-RequiredDirectories {
    Write-ColorOutput "🔍 Creating required directories..." $Blue
    
    $directories = @("data", "logs", "temp", "models", "core", "services")
    
    foreach ($dir in $directories) {
        if (-not (Test-Path $dir)) {
            New-Item -ItemType Directory -Path $dir -Force | Out-Null
        }
    }
    
    Write-ColorOutput "✅ Required directories created" $Green
}

function Start-DockerEnvironment {
    Write-ColorOutput "🐳 Starting Docker environment..." $Blue
    
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        Write-ColorOutput "❌ Docker not found. Please install Docker Desktop" $Red
        return $false
    }
    
    try {
        docker-compose up -d
        if ($LASTEXITCODE -eq 0) {
            Write-ColorOutput "✅ Docker environment started successfully" $Green
            Write-ColorOutput "📊 Services available at:" $Blue
            Write-Host "   - AURA Console Backend: http://localhost:8001"
            Write-Host "   - Redis Cache: localhost:6379"
            Write-Host "   - TigerBeetle Ledger: localhost:3000"
            return $true
        } else {
            Write-ColorOutput "❌ Failed to start Docker environment" $Red
            return $false
        }
    } catch {
        Write-ColorOutput "❌ Error starting Docker environment: $_" $Red
        return $false
    }
}

function Start-Server {
    Write-ColorOutput "🚀 Starting AURA CONSOLE Backend..." $Blue
    
    try {
        if ($Production) {
            # Production mode with Gunicorn
            Write-ColorOutput "🏭 Starting in production mode..." $Blue
            python -m gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind "${Host}:${Port}"
        } else {
            # Development mode with Uvicorn
            Write-ColorOutput "🛠️ Starting in development mode..." $Blue
            python -m uvicorn main:app --host $Host --port $Port --reload
        }
    } catch {
        Write-ColorOutput "❌ Server startup failed: $_" $Red
        exit 1
    }
}

function Show-ServerInfo {
    Write-Host ""
    Write-Host "=" * 60
    Write-ColorOutput "🚀 AURA CONSOLE Backend is starting..." $Green
    Write-ColorOutput "📊 Dashboard will be available at:" $Blue
    Write-Host "   - Backend API: http://localhost:$Port"
    Write-Host "   - Health Check: http://localhost:$Port/health"
    Write-Host "   - API Documentation: http://localhost:$Port/docs"
    Write-Host "   - Server-Sent Events: http://localhost:$Port/api/events"
    Write-Host "   - WebSocket Voice: ws://localhost:$Port/api/voice"
    Write-Host ""
    Write-ColorOutput "🎤 Voice Commands Available:" $Blue
    Write-Host "   - 'Activate the security guardian'"
    Write-Host "   - 'Run full system diagnostics'"
    Write-Host "   - 'Generate system report'"
    Write-Host "   - 'Check compliance status'"
    Write-Host "=" * 60
    Write-Host ""
}

# Main execution
Show-Header

if ($Docker) {
    # Docker mode
    Write-ColorOutput "🐳 Starting in Docker mode..." $Blue
    if (-not (Start-DockerEnvironment)) {
        exit 1
    }
} else {
    # Native mode
    Write-ColorOutput "🔍 Running pre-flight checks..." $Blue
    
    if (-not (Test-PythonVersion)) { exit 1 }
    if (-not (Test-EnvironmentFile)) { exit 1 }
    
    New-RequiredDirectories
    
    if (-not (Install-Dependencies)) { exit 1 }
    
    Test-RequiredServices
    
    Write-ColorOutput "✅ All pre-flight checks passed" $Green
    
    Show-ServerInfo
    
    Start-Server
}

Write-ColorOutput "🔄 AURA CONSOLE Backend shutdown complete" $Blue
