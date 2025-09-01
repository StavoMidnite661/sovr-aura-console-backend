# SOVR Empire Command & Control Dashboard
# Development Environment Launcher

# ASCII Art Banner
$sovrBanner = @"

   ███████╗ ██████╗ ██╗   ██╗██████╗     ██████╗ ███████╗██╗   ██╗
   ██╔════╝██╔═══██╗██║   ██║██╔══██╗    ██╔══██╗██╔════╝██║   ██║
   ███████╗██║   ██║██║   ██║██████╔╝    ██║  ██║█████╗  ██║   ██║
   ╚════██║██║   ██║╚██╗ ██╔╝██╔══██╗    ██║  ██║██╔══╝  ╚██╗ ██╔╝
   ███████║╚██████╔╝ ╚████╔╝ ██║  ██║    ██████╔╝███████╗ ╚████╔╝ 
   ╚══════╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝    ╚═════╝ ╚══════╝  ╚═══╝  
                                                                    
   Development Environment - The Future of Finance
"@

Write-Host $sovrBanner -ForegroundColor Cyan
Write-Host ""
Write-Host "🏰 Launching SOVR Empire Development Environment..." -ForegroundColor Magenta
Write-Host "   Initializing system components and security protocols..." -ForegroundColor DarkGray
Write-Host ""

# Initialize progress bar
$progressParams = @{
    Activity = "SOVR Empire Development Setup"
    Status = "Checking system requirements..."
    PercentComplete = 0
}
Write-Progress @progressParams

# Check Node.js installation
try {
    $nodeVersion = node -v
    Write-Host "✓ Node.js detected: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Node.js not found. Please install Node.js to continue." -ForegroundColor Red
    exit 1
}

# Update progress
$progressParams.PercentComplete = 30
$progressParams.Status = "Checking dependencies..."
Write-Progress @progressParams

# Check for npm packages
if (-not (Test-Path "node_modules")) {
    Write-Host "📦 Installing dependencies..." -ForegroundColor Yellow
    Write-Host "   This may take a few minutes..." -ForegroundColor DarkGray
    
    $progressParams.Status = "Installing dependencies..."
    Write-Progress @progressParams
    
    npm install
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Failed to install dependencies." -ForegroundColor Red
        Write-Host "   Please check your network connection and try again." -ForegroundColor Red
        Write-Host "   Run 'npm install' manually to see detailed error messages." -ForegroundColor Yellow
        exit 1
    }
    Write-Host "✓ Dependencies installed successfully" -ForegroundColor Green
}

$progressParams.PercentComplete = 60
$progressParams.Status = "Preparing development server..."
Write-Progress @progressParams

# Function to find an available port starting from the given port
function Find-AvailablePort {
    param (
        [int]$StartPort = 3000
    )
    $port = $StartPort
    $maxPort = $StartPort + 10  # Try up to 10 ports

    while ($port -le $maxPort) {
        $listener = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, $port)
        try {
            $listener.Start()
            $listener.Stop()
            return $port
        } catch {
            $port++
        }
    }
    throw "No available ports found in range $StartPort-$maxPort"
}

# Get an available port
try {
    $port = Find-AvailablePort -StartPort 3000
    if ($port -ne 3000) {
        Write-Host "ℹ️ Port 3000 is in use, using port $port instead" -ForegroundColor Yellow
    }
} catch {
    Write-Host "❌ Failed to find an available port" -ForegroundColor Red
    exit 1
}

# Function to launch the default browser
function Start-DefaultBrowser {
    param (
        [string]$Url
    )
    
    try {
        if ($PSVersionTable.PSVersion.Major -ge 6) {
            # PowerShell Core (cross-platform)
            Start-Process $Url
        } else {
            # Windows PowerShell
            [System.Diagnostics.Process]::Start($Url)
        }
        Write-Host "✓ Launched browser successfully" -ForegroundColor Green
    } catch {
        Write-Host "⚠️ Could not launch browser automatically" -ForegroundColor Yellow
        Write-Host "   Please open $Url manually" -ForegroundColor DarkGray
    }
}

# Start the development environment
Write-Host ""
Write-Host "🚀 Starting development server..." -ForegroundColor Yellow
Write-Host "   The server will be available at " -NoNewline
Write-Host "http://localhost:$port" -ForegroundColor Cyan
Write-Host ""
Write-Host "💡 Quick Tips:" -ForegroundColor Magenta
Write-Host "   • Press " -NoNewline
Write-Host "Ctrl+C" -ForegroundColor Yellow -NoNewline
Write-Host " to stop the server"
Write-Host "   • View real-time logs in the terminal"
Write-Host "   • Check the browser console for detailed debugging"
Write-Host ""

$progressParams.PercentComplete = 100
$progressParams.Status = "Server starting..."
Write-Progress @progressParams
Start-Sleep -Milliseconds 200
Write-Progress -Activity "SOVR Empire Development Setup" -Completed

# Set environment variable for port
$env:VITE_PORT = $port

# Start browser after a short delay to allow server to start
Start-Job -ScriptBlock {
    Start-Sleep -Seconds 2
    $Url = "http://localhost:$using:port"
    if ($using:PSVersionTable.PSVersion.Major -ge 6) {
        Start-Process $Url
    } else {
        [System.Diagnostics.Process]::Start($Url)
    }
}

# Start development server
npm run dev

# The script will naturally exit when the dev server is stopped
Write-Host ""
Write-Host "👋 SOVR Empire development environment has been shut down." -ForegroundColor Cyan
Write-Host "   Thank you for building the future of finance with SOVR Empire!" -ForegroundColor DarkGray
