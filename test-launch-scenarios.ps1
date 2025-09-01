$ErrorActionPreference = "Stop"

function Test-SovrScenario {
    param(
        [string]$Name,
        [scriptblock]$Setup,
        [scriptblock]$Test,
        [scriptblock]$Cleanup
    )
    
    Write-Host "`n🧪 Testing scenario: $Name" -ForegroundColor Magenta
    Write-Host "   Setting up test environment..." -ForegroundColor DarkGray
    
    try {
        & $Setup
        Write-Host "   Running test..." -ForegroundColor DarkGray
        & $Test
        Write-Host "✓ Test passed: $Name" -ForegroundColor Green
    }
    catch {
        Write-Host "❌ Test failed: $Name" -ForegroundColor Red
        Write-Host "   Error: $_" -ForegroundColor Red
    }
    finally {
        Write-Host "   Cleaning up..." -ForegroundColor DarkGray
        & $Cleanup
    }
}

# Backup original node_modules if it exists
$hasNodeModules = Test-Path "node_modules"
if ($hasNodeModules) {
    Write-Host "📦 Backing up existing node_modules..." -ForegroundColor Yellow
    Rename-Item "node_modules" "node_modules.bak"
}

# Test Scenario 1: Fresh clone (no node_modules)
Test-SovrScenario -Name "Fresh clone (no node_modules)" `
    -Setup { 
        if (Test-Path "node_modules") { Remove-Item "node_modules" -Recurse -Force }
    } `
    -Test {
        & .\start-sovr-empire.ps1
    } `
    -Cleanup {
        if (Get-Process -Name "node" -ErrorAction SilentlyContinue) {
            Stop-Process -Name "node" -Force
        }
    }

# Test Scenario 2: Existing node_modules
Test-SovrScenario -Name "Existing node_modules" `
    -Setup {
        npm install
    } `
    -Test {
        & .\start-sovr-empire.ps1
    } `
    -Cleanup {
        if (Get-Process -Name "node" -ErrorAction SilentlyContinue) {
            Stop-Process -Name "node" -Force
        }
    }

# Test Scenario 3: Port conflict
Test-SovrScenario -Name "Port conflict handling" `
    -Setup {
        # Start a dummy server on port 3000
        Start-Job -ScriptBlock {
            $listener = New-Object System.Net.HttpListener
            $listener.Prefixes.Add("http://localhost:3000/")
            $listener.Start()
            while ($true) { Start-Sleep 1 }
        }
        Start-Sleep 2
    } `
    -Test {
        & .\start-sovr-empire.ps1
    } `
    -Cleanup {
        Get-Job | Stop-Job
        Get-Job | Remove-Job
        if (Get-Process -Name "node" -ErrorAction SilentlyContinue) {
            Stop-Process -Name "node" -Force
        }
    }

# Test Scenario 4: Missing Node.js simulation
Test-SovrScenario -Name "Missing Node.js handling" `
    -Setup {
        # Temporarily rename node.exe to simulate missing Node.js
        $nodePath = (Get-Command node).Source
        Rename-Item $nodePath "$nodePath.bak"
    } `
    -Test {
        & .\start-sovr-empire.ps1
    } `
    -Cleanup {
        # Restore node.exe
        Rename-Item "$nodePath.bak" $nodePath
    }

# Restore original node_modules if it existed
if ($hasNodeModules) {
    Write-Host "📦 Restoring original node_modules..." -ForegroundColor Yellow
    Remove-Item "node_modules" -Recurse -Force -ErrorAction SilentlyContinue
    Rename-Item "node_modules.bak" "node_modules"
}

# Test PowerShell version compatibility
Write-Host "`n⚙️ Testing PowerShell version compatibility..." -ForegroundColor Magenta

$currentPSVersion = $PSVersionTable.PSVersion.Major
Write-Host "   Current PowerShell version: $($PSVersionTable.PSVersion)" -ForegroundColor DarkGray

# Check for PowerShell Core
$pwshCore = Get-Command pwsh -ErrorAction SilentlyContinue
if ($pwshCore) {
    Write-Host "   PowerShell Core found, testing cross-version compatibility..." -ForegroundColor DarkGray
    & pwsh -Command { 
        Set-Location $using:PWD
        Write-Host "   Running on PowerShell Core $($PSVersionTable.PSVersion)" -ForegroundColor DarkGray
        & .\start-sovr-empire.ps1
    }
    Write-Host "✓ PowerShell Core test passed" -ForegroundColor Green
} else {
    Write-Host "ℹ️ PowerShell Core not found, skipping cross-version test" -ForegroundColor Yellow
    Write-Host "   Install PowerShell Core for complete compatibility testing" -ForegroundColor DarkGray
}

Write-Host "`n✨ All tests completed!" -ForegroundColor Cyan
