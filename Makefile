# Makefile for managing the backend development lifecycle.

# --- Pre-flight Check for Virtual Environment ---
# The 'guard-VENV_DIR' is a special target that acts as a check.
# It ensures the virtual environment directory exists before running other commands.
# If it doesn't exist, it stops and instructs the user to run setup.sh.
 guard-VENV_DIR: 
	@if [ ! -d "venv" ]; then \
		echo "Error: Virtual environment not found."; \
		echo "Please run './setup.sh' from the backend directory to create it."; \
		exit 1; \
	fi

# --- Variable Definitions ---
# Define variables for the virtual environment executables.
# This makes the commands cleaner and easier to manage.
VENV_BIN=venv/bin
PYTEST=$(VENV_BIN)/pytest
BLACK=$(VENV_BIN)/black
FLAKE8=$(VENV_BIN)/flake8
PIP=$(VENV_BIN)/pip

# --- Target Definitions ---

# Phony targets are rules that don't represent files. They are used for commands.
# This prevents 'make' from getting confused if a file named 'all' or 'test' is created.
.PHONY: all test clean format lint dependencies

# The default target that runs when you just type 'make'.
# It ensures code quality checks are run, and then executes the tests.
all: guard-VENV_DIR lint format test

# Target: dependencies
# Installs or updates all the required Python packages from requirements.txt.
# Assumes the virtual environment is already created.
dependencies: guard-VENV_DIR
	@echo "Installing/updating dependencies from requirements.txt..."
	@$(PIP) install -r requirements.txt

# Target: test
# Runs the full pytest suite with verbose output and a full summary report.
test: guard-VENV_DIR
	@echo "Running tests with detailed output..."
	@$(PYTEST) tests/ -v -rA

# Target: clean
# Removes temporary artifacts like Python cache and test cache.
# This command is non-destructive and safe to run at any time.
clean:
	@echo "Cleaning up temporary artifacts..."
	@rm -rf .pytest_cache/
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@echo "Cleanup complete."

# Target: format
# Automatically formats the code using the 'black' code formatter.
format: guard-VENV_DIR
	@echo "Formatting code with black..."
	@$(BLACK) app/ tests/

# Target: lint
# Checks the code for style issues and errors using 'flake8'.
lint: guard-VENV_DIR
	@echo "Linting code with flake8..."
	@$(FLAKE8) app/ tests/
