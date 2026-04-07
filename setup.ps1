# Environment setup script for Windows with PowerShell

# --- Color-coded Log Functions ---
function Write-Info {
    param ([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Green
}

function Write-Warn {
    param ([string]$Message)
    Write-Host "[WARN] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param ([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

# --- Script Start ---
Write-Info "Starting Windows environment setup script."

# 1. Detect Python 3
Write-Info "Checking for Python installation..."
$pythonExe = $null
try {
    $pythonExe = Get-Command python3 -ErrorAction Stop
} catch {
    try {
        $pythonExe = Get-Command python -ErrorAction Stop
    } catch {
        Write-Error "Python was not found on your system."
        Write-Warn "Please install the latest version of Python from https://www.python.org/downloads/"
        Write-Warn "Important: During installation, check the 'Add Python to PATH' box before proceeding."
        exit 1
    }
}

Write-Info "Python found at: $($pythonExe.Source)"
Write-Info "Version: $($pythonExe.Version)"

# 2. Create Virtual Environment (venv)
$venvDir = ".\venv"
if (Test-Path -Path $venvDir) {
    Write-Info "The virtual environment 'venv' already exists. Skipping creation."
} else {
    Write-Info "Creating virtual environment in 'venv'..."
    & $pythonExe -m venv venv
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to create the virtual environment. Check your permissions and Python installation."
        exit 1
    }
    Write-Info "Virtual environment created successfully."
}

# 3. Ask and Install Dependencies
$response = Read-Host "Do you want to install the dependencies from 'requirements.txt' now? (y/n)"
if ($response -match '^[Yy]') {
    Write-Info "Installing dependencies... This may take a moment."
    $pipExe = ".\venv\Scripts\pip.exe"
    & $pipExe install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to install dependencies. Check the console for more details."
        exit 1
    }
    Write-Info "Dependencies installed successfully!"
} else {
    Write-Warn "Dependency installation skipped by the user."
}

# 4. Final Instructions
Write-Host ""
Write-Info "--- Setup completed successfully! ---"
Write-Info "To start developing, activate your virtual environment with the command:"
Write-Host "
    .\venv\Scripts\Activate.ps1
" -ForegroundColor Yellow
Write-Info "After activating, you can start the server with:"
Write-Host "
    python run.py
" -ForegroundColor Yellow
