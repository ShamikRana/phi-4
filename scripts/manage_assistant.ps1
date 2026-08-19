# Phi-4 Mini Assistant Server Manager
# PowerShell script to manage the assistant server on Windows
#
# Usage:
#   .\manage_assistant.ps1 start
#   .\manage_assistant.ps1 stop
#   .\manage_assistant.ps1 status
#   .\manage_assistant.ps1 chat "Your question"

param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("start", "stop", "status", "chat")]
    [string]$Action,

    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$Args
)

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$ServerPort = 8000
$ServerHost = "127.0.0.1"
$ServerUrl = "http://$($ServerHost):$ServerPort"
$LogFile = "$ProjectRoot\assistant_server.log"

# =============================================================================
# Helper Functions
# =============================================================================

function Install-Dependencies {
    Write-Host "Checking and installing dependencies..." -ForegroundColor Cyan
    
    python -c "import fastapi; import uvicorn; import requests" -ErrorAction SilentlyContinue
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Installing required packages..." -ForegroundColor Yellow
        pip install fastapi uvicorn requests -q
        
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Error: Failed to install packages" -ForegroundColor Red
            exit 1
        }
    }
    
    Write-Host "✓ Dependencies OK" -ForegroundColor Green
}

function Start-Server {
    Write-Host "Starting Phi-4 Mini Assistant Server..." -ForegroundColor Cyan
    
    # Check if already running
    $existingProcess = Get-Process -Name "python" -ErrorAction SilentlyContinue | 
        Where-Object { $_.CommandLine -like "*phi4_assistant_server.py*" }
    
    if ($existingProcess) {
        Write-Host "Error: Server is already running (PID: $($existingProcess.Id))" -ForegroundColor Red
        Write-Host "Use 'manage_assistant.ps1 stop' to stop it first" -ForegroundColor Yellow
        return
    }
    
    # Install dependencies first
    Install-Dependencies
    
    # Start server in background
    Write-Host "Starting server process..." -ForegroundColor Yellow
    
    $processArgs = @(
        "$ProjectRoot\scripts\phi4_assistant_server.py",
        "--host", $ServerHost,
        "--port", $ServerPort
    )
    
    Start-Process -FilePath python -ArgumentList $processArgs `
        -WindowStyle Normal `
        -WorkingDirectory $ProjectRoot `
        -RedirectStandardOutput $LogFile `
        -PassThru | Out-Null
    
    Write-Host "Server process started" -ForegroundColor Yellow
    Write-Host "Waiting for server to be ready..." -ForegroundColor Cyan
    
    # Wait for server to be ready
    $maxAttempts = 30
    $attempts = 0
    
    while ($attempts -lt $maxAttempts) {
        try {
            $response = Invoke-WebRequest -Uri "$ServerUrl/health" -UseBasicParsing -TimeoutSec 2 -ErrorAction SilentlyContinue
            
            if ($response.StatusCode -eq 200) {
                Write-Host "✓ Server is ready!" -ForegroundColor Green
                Write-Host ""
                Write-Host "Server is running at: $ServerUrl" -ForegroundColor Green
                Write-Host "API Documentation: $ServerUrl/docs" -ForegroundColor Cyan
                Write-Host ""
                Write-Host "Send messages using:" -ForegroundColor Green
                Write-Host '  python scripts\phi4_assistant_client.py "Your question"' -ForegroundColor Cyan
                Write-Host ""
                Write-Host "Log file: $LogFile" -ForegroundColor Gray
                return
            }
        }
        catch {
            # Server not ready yet
        }
        
        Start-Sleep -Milliseconds 500
        $attempts++
    }
    
    Write-Host "Warning: Server may still be initializing (loading model)..." -ForegroundColor Yellow
    Write-Host "Check the log file: $LogFile" -ForegroundColor Gray
}

function Stop-Server {
    Write-Host "Stopping Phi-4 Mini Assistant Server..." -ForegroundColor Cyan
    
    $pythonProcesses = Get-Process -Name "python" -ErrorAction SilentlyContinue | 
        Where-Object { $_.CommandLine -like "*phi4_assistant_server.py*" }
    
    if (-not $pythonProcesses) {
        Write-Host "Error: No assistant server process found" -ForegroundColor Red
        return
    }
    
    foreach ($proc in $pythonProcesses) {
        Write-Host "Stopping process (PID: $($proc.Id))..." -ForegroundColor Yellow
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    }
    
    Start-Sleep -Seconds 1
    
    $remainingProcesses = Get-Process -Name "python" -ErrorAction SilentlyContinue | 
        Where-Object { $_.CommandLine -like "*phi4_assistant_server.py*" }
    
    if ($remainingProcesses) {
        Write-Host "✗ Failed to stop server" -ForegroundColor Red
    }
    else {
        Write-Host "✓ Server stopped" -ForegroundColor Green
    }
}

function Show-Status {
    Write-Host "Checking Phi-4 Mini Assistant Server status..." -ForegroundColor Cyan
    Write-Host ""
    
    # Check process
    $pythonProcesses = Get-Process -Name "python" -ErrorAction SilentlyContinue | 
        Where-Object { $_.CommandLine -like "*phi4_assistant_server.py*" }
    
    if ($pythonProcesses) {
        Write-Host "Process Status: " -NoNewline
        Write-Host "RUNNING" -ForegroundColor Green
        Write-Host "PID: $($pythonProcesses.Id)"
    }
    else {
        Write-Host "Process Status: " -NoNewline
        Write-Host "STOPPED" -ForegroundColor Red
    }
    
    Write-Host ""
    
    # Check server health
    try {
        $response = Invoke-WebRequest -Uri "$ServerUrl/health" -UseBasicParsing -TimeoutSec 2 -ErrorAction SilentlyContinue
        
        if ($response.StatusCode -eq 200) {
            $health = $response.Content | ConvertFrom-Json
            
            Write-Host "Server Health: " -NoNewline
            Write-Host "HEALTHY" -ForegroundColor Green
            Write-Host "Model Loaded: " -NoNewline
            
            if ($health.model_loaded) {
                Write-Host "YES" -ForegroundColor Green
            }
            else {
                Write-Host "NO (Loading...)" -ForegroundColor Yellow
            }
            
            Write-Host "API Docs: $ServerUrl/docs" -ForegroundColor Cyan
        }
    }
    catch {
        Write-Host "Server Health: " -NoNewline
        Write-Host "UNREACHABLE" -ForegroundColor Red
    }
    
    Write-Host ""
    
    # Show log snippet
    if (Test-Path $LogFile) {
        Write-Host "Recent logs:" -ForegroundColor Cyan
        Write-Host "---" -ForegroundColor Gray
        Get-Content $LogFile -Tail 5 | ForEach-Object { Write-Host $_ -ForegroundColor Gray }
        Write-Host "---" -ForegroundColor Gray
    }
}

function Send-Chat {
    param([string[]]$Message)
    
    $messageText = $Message -join " "
    
    if ([string]::IsNullOrWhiteSpace($messageText)) {
        Write-Host "Error: No message provided" -ForegroundColor Red
        Write-Host "Usage: .\manage_assistant.ps1 chat 'Your question here'" -ForegroundColor Yellow
        return
    }
    
    Write-Host "Sending message to assistant..." -ForegroundColor Cyan
    Write-Host ""
    
    try {
        $response = Invoke-WebRequest -Uri "$ServerUrl/chat" `
            -Method POST `
            -Body (ConvertTo-Json @{ message = $messageText }) `
            -ContentType "application/json" `
            -UseBasicParsing `
            -TimeoutSec 120 `
            -ErrorAction Stop
        
        if ($response.StatusCode -eq 200) {
            $result = $response.Content | ConvertFrom-Json
            
            Write-Host "Response:" -ForegroundColor Green
            Write-Host "─" * 60 -ForegroundColor Gray
            Write-Host $result.response
            Write-Host "─" * 60 -ForegroundColor Gray
            Write-Host "Tokens generated: $($result.tokens_generated)" -ForegroundColor Gray
        }
    }
    catch {
        Write-Host "Error: " -NoNewline -ForegroundColor Red
        
        if ($_.Exception.Message -like "*Connection refused*") {
            Write-Host "Could not connect to server at $ServerUrl" -ForegroundColor Red
            Write-Host "Make sure the server is running:" -ForegroundColor Yellow
            Write-Host "  .\manage_assistant.ps1 start" -ForegroundColor Cyan
        }
        else {
            Write-Host $_.Exception.Message -ForegroundColor Red
        }
    }
}

# =============================================================================
# Main
# =============================================================================

switch ($Action.ToLower()) {
    "start" {
        Start-Server
    }
    "stop" {
        Stop-Server
    }
    "status" {
        Show-Status
    }
    "chat" {
        Send-Chat $Args
    }
    default {
        Write-Host "Unknown action: $Action" -ForegroundColor Red
    }
}
