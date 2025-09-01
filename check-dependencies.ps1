function Test-NodeDependencies {
    # Initialize result object
    $result = @{
        NodeInstalled = $false
        NpmInstalled = $false
        NodeVersion = $null
        NpmVersion = $null
        DependenciesMet = $false
        Details = ""
    }

    # Check for Node.js
    $nodeCommand = Get-Command node -ErrorAction SilentlyContinue
    if ($nodeCommand) {
        $result.NodeInstalled = $true
        $nodeVersionOutput = & node --version
        # Remove 'v' prefix from version string
        $result.NodeVersion = $nodeVersionOutput.TrimStart('v')
        
        # Parse version for comparison
        $nodeVersionParts = $result.NodeVersion -split '\.'
        $nodeMajorVersion = [int]$nodeVersionParts[0]
        
        if ($nodeMajorVersion -lt 18) {
            $result.Details += "Node.js version $($result.NodeVersion) is installed but version 18+ is recommended for React 19.`n"
        } else {
            $result.Details += "Node.js version $($result.NodeVersion) is installed and meets requirements.`n"
        }
    } else {
        $result.Details += "Node.js is not installed.`n"
    }

    # Check for npm
    $npmCommand = Get-Command npm -ErrorAction SilentlyContinue
    if ($npmCommand) {
        $result.NpmInstalled = $true
        $npmVersionOutput = & npm --version
        $result.NpmVersion = $npmVersionOutput
        $result.Details += "npm version $($result.NpmVersion) is installed.`n"
    } else {
        $result.Details += "npm is not installed.`n"
    }

    # Determine if all dependencies are met
    # Requirements: Node.js 18+ and npm must be present
    if ($result.NodeInstalled -and $result.NpmInstalled) {
        $nodeMajorVersion = [int]($result.NodeVersion -split '\.')[0]
        $result.DependenciesMet = ($nodeMajorVersion -ge 18)
    }

    # Add summary of requirements status
    $result.Details += "`nDependency Requirements Status:`n"
    $result.Details += "- Node.js 18+ installed: $(if ($result.NodeInstalled -and $nodeMajorVersion -ge 18) { 'Yes' } else { 'No' })`n"
    $result.Details += "- npm installed: $(if ($result.NpmInstalled) { 'Yes' } else { 'No' })`n"
    $result.Details += "All dependencies met: $(if ($result.DependenciesMet) { 'Yes' } else { 'No' })"

    return $result
}

# Example usage:
$deps = Test-NodeDependencies
Write-Host $deps.Details
return $deps.DependenciesMet
