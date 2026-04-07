#!/bin/bash
# Environment setup script for the backend (optimized for Linux and macOS)

# --- Colors and Log Functions ---
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# --- Script Start ---
info "Starting backend environment setup script."

# 1. Detect Python 3
info "Checking for Python 3 installation..."
if ! command -v python3 &> /dev/null; then
    error "Python 3 not found."
    warn "This project requires Python 3."
    
    # Suggest installation command based on OS
    OS_TYPE=$(uname)
    if [[ "$OS_TYPE" == "Linux" ]]; then
        # Assuming a Debian-based distribution (Ubuntu, Mint, etc.)
        warn "To install Python 3 on your system (Debian/Ubuntu-based), run the following command:"
        echo -e "\n    ${YELLOW}sudo apt update && sudo apt install python3 python3-venv${NC}\n"
    elif [[ "$OS_TYPE" == "Darwin" ]]; then # Darwin is the kernel name for macOS
        warn "To install Python 3 on macOS using Homebrew, run the following command:"
        echo -e "\n    ${YELLOW}brew install python3${NC}\n"
        warn "If you don't have Homebrew, visit https://brew.sh to install it."
    else
        warn "Please install Python 3 manually for your operating system and run this script again."
    fi
    exit 1
fi

PYTHON_CMD="python3"
info "Python 3 found: $(command -v $PYTHON_CMD)"
info "Version: $($PYTHON_CMD --version)"

# 2. Create Virtual Environment (venv)
VENV_DIR="venv"
if [ -d "$VENV_DIR" ]; then
    info "The virtual environment '${VENV_DIR}' already exists. Skipping creation."
else
    info "Creating virtual environment in '${VENV_DIR}'... "
    $PYTHON_CMD -m venv $VENV_DIR
    if [ $? -ne 0 ]; then
        error "Failed to create the virtual environment."
        warn "This can happen if the 'python3-venv' package is not installed."
        warn "On Debian/Ubuntu systems, try running: sudo apt install python3-venv"
        exit 1
    fi
    info "Virtual environment created successfully."
fi

# 3. Ask and Install Dependencies
read -p "Do you want to install the dependencies from 'requirements.txt' now? (y/n) " -n 1 -r
echo

if [[ $REPLY =~ ^[Yy]$ ]]; then
    info "Activating the virtual environment to install dependencies..."
    # Activates, installs, and deactivates, or simply uses the venv's pip executable
    
    PIP_CMD="$VENV_DIR/bin/pip"
    
    info "Installing dependencies with $PIP_CMD... This may take a moment."
    $PIP_CMD install -r requirements.txt
    
    if [ $? -ne 0 ]; then
        error "Failed to install dependencies. Check the console for more details."
        exit 1
    fi
    info "Dependencies installed successfully!"
else
    warn "Dependency installation skipped by the user."
fi

# 4. Final Instructions
echo -e "\n${GREEN}--- Setup completed successfully! ---${NC}"
info "To start developing, activate your virtual environment with the command:"
echo -e "\n    ${YELLOW}source ${VENV_DIR}/bin/activate${NC}\n"
info "After activating, you can start the server with:"
echo -e "\n    ${YELLOW}python run.py${NC}\n"
