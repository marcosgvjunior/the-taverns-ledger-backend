[![CI](https://github.com/marcosgvjunior/the-taverns-ledger-backend/actions/workflows/ci.yml/badge.svg)](https://github.com/marcosgvjunior/the-taverns-ledger-backend/actions/workflows/ci.yml)
[![Coverage Status](https://coveralls.io/repos/github/marcosgvjunior/the-taverns-ledger-backend/badge.svg?branch=main)](https://coveralls.io/github/marcosgvjunior/the-taverns-ledger-backend?branch=main)
[![Project Status: Active](https://img.shields.io/badge/status-active-success.svg)](https://github.com/marcosgvjunior/the-taverns-ledger-backend)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

# The Tavern's Ledger (Backend)

> The Tavern's Ledger is a full-stack cataloging system built with Flask. While it carries the thematic charm of an RPG tavern's inventory, its modular architecture is designed to be flexible and serve multiple purposes. Think of it as a robust foundation for any application that needs to manage a catalog of "things," whether they are products in a store, assets in a game, personal documents, or a dataset for data science.

## Summary

1.  [MVP Contributions (Backend)](#1-mvp-contributions-backend)
2.  [Project Overview](#2-project-overview)
3.  [Project Structure](#3-project-structure)
4.  [Application Architecture](#4-application-architecture)
5.  [Setup and Execution](#5-setup-and-execution)
6.  [Detailed Documentation](#6-detailed-documentation)
7.  [Development Workflow (Using Make)](#7-development-workflow-using-make)
8.  [Contributing](#8-contributing)
9.  [License](#9-license)
10. [References](#10-references)

---

## 1. MVP Contributions (Backend)

*   **Robust Flask API**: A RESTful API built with Flask, following best practices for organization with Blueprints.
*   **Evolving Database Architecture**: The system started with a simple model and evolved into a normalized structure with multiple tables (`Product`, `Category`), demonstrating a realistic database design process.
*   **Automatic Data Enrichment**: The backend automatically enriches data by inferring product categories from the uploaded file type, a key technique in data pipelines.
*   **Design-First Documentation**: The documentation (`DATABASE.md`) is not an afterthought but the blueprint that guided the implementation, ensuring clarity and maintainability.
*   **Self-Documenting API with Swagger**: Integration with Flask-Swagger-UI to generate interactive API documentation, facilitating testing and API consumption.
*   **Data Validation and Security**: Implements robust server-side validation, including file content verification for security.

## 2. Project Overview

This is the backend for the Introduction to Software Engineering course MVP. Built with Python, Flask, and SQLite, it provides a RESTful API for the frontend application.

## 3. Project Structure

```
backend/
├── app/
│   ├── __init__.py       # Initializes the Flask application and its extensions.
│   ├── models.py         # Defines data models (SQLAlchemy ORM).
│   ├── README.md         # Documentation specific to the app module.
│   └── routes.py         # Defines API endpoints (Flask routes).
├── docs/
│   ├── CONTRIBUTING.md           # Engineering principles and contribution guidelines.
│   ├── CONTRIBUTIONS_ANALYSIS.md # Analysis of technical contributions.
│   ├── DATABASE.md               # Design-first documentation for the database schema.
│   ├── DOCKER_SETUP.md           # Guide for setting up the Docker environment.
│   ├── FLOW.md                   # Detailed analysis of the request and code flow.
│   └── database-verification.md  # Guide for direct database inspection.
├── instance/
│   └── README.md         # Placeholder for instance-specific files (e.g., database).
├── tests/
│   ├── __init__.py       # Makes the tests directory a Python package.
│   ├── README.md         # Documentation for the test suite.
│   └── test_app.py       # Pytest test suite for the application.
├── uploads/
│   └── README.md         # Placeholder for user-uploaded files.
├── .dockerignore         # Specifies files for Docker to ignore.
├── .gitignore            # Specifies files for Git to ignore.
├── Dockerfile            # Defines the container image for the backend.
├── docker-compose.yml    # Orchestrates the Docker services.
├── LICENSE               # Project's MIT license file.
├── Makefile              # Automates common development tasks.
├── README.md             # This file.
├── requirements.txt      # Python dependencies.
├── run.py                # Main entry point to run the application.
├── setup.ps1             # Environment setup script for Windows (PowerShell).
└── setup.sh              # Environment setup script for macOS/Linux.
```

## 4. Application Architecture

This backend follows a modular architecture to separate responsibilities and facilitate maintenance.

*   `run.py`: The application's entry point. Its sole function is to import and run the main Flask application instance, keeping the initialization code clean and separate.

*   `app/__init__.py`: The heart of the application. It uses the "application factory" pattern. The `create_app()` function initializes Flask, configures the SQLite database, registers the routes (Blueprints), and initializes extensions.

*   `app/models.py`: Defines the data structure. The `Product` class is a SQLAlchemy model that maps product fields to columns in a database table.

*   `app/routes.py`: Where the API logic resides. It defines all RESTful endpoints for `CREATE`, `GET`, `UPDATE`, and `DELETE` operations.

### Configuration Endpoint

To ensure the frontend and backend are always synchronized regarding business rules, the API provides a configuration endpoint.

**Endpoint:** `GET /config`

This endpoint serves as a **single source of truth** for validations. The frontend **must** consume this endpoint to dynamically configure itself.

**Example Response (`GET /config`):**
```json
{
  "allowed_extensions": ["gif", "jpeg", "jpg", "pdf", "png", "txt"],
  "max_description_length": 256,
  "max_name_length": 128,
  "patterns": {
    "description": "^[\\p{L}0-9_ .,]+$",
    "filename_base": "^[a-zA-Z0-9_-]+$",
    "name": "^[\\p{L}0-9_ ]+$"
  },
  "seed_products": []
}
```

### Request Flow

The following diagram illustrates how an HTTP request is processed, from the client to the database and back.

```mermaid
graph TD
    subgraph Frontend Client
        A[Browser running index.html from file:///]
    end

    subgraph Backend Server
        B(WSGI Server)
        C{Flask Application}
        D(Blueprint `main`)
        E["get_products() in routes.py"]
        F["Product Model in models.py"]
        G[(SQLite Database)]
        H(JSON Response)
    end

    A -->|Request: GET /products| B;
    B -->|Forwards to| C;
    C -->|Finds the route| D;
    D -->|Executes the view| E;
    E -->|Queries via ORM| F;
    F -->|Generates SQL| G;
    G -->|Returns raw data| F;
    F -->|Hydrates Python objects| D;
    D -->|Serializes to JSON| C;
    C -->|Packages HTTP Response| B;
    B -->|Sends Response| A;
```

**➤ For an in-depth analysis of each step, including infrastructure details and security risks, [see the Detailed Request Flow document](docs/FLOW.md).**

## 5. Setup and Execution

### Quick Setup (Recommended)

Automated scripts are available to set up the environment. Open a terminal in the `backend` folder and follow the instructions for your system.

*   **For Windows**: In **PowerShell**, run:
    ```powershell
    Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
    .\setup.ps1
    ```

*   **For macOS & Linux**: In your terminal, run:
    ```bash
    chmod +x setup.sh
    ./setup.sh
    ```

### How to Run the Application

1.  **Activate the Virtual Environment**
    *   **Windows (PowerShell):** `.\venv\Scripts\Activate.ps1`
    *   **macOS & Linux:** `source venv/bin/activate`

2.  **Start the Flask Server**
    With the environment active, use the recommended `flask run` command. This is the standard way to run a Flask application and enables development features like the debugger and auto-reloader.

    ```bash
    flask run
    ```

    As an alternative, you can also use the original script:
    ```bash
    python run.py
    ```

3.  **Access the Application**
    *   **API Base:** `http://127.0.0.1:5000`
    *   **Interactive Documentation (Swagger UI):** `http://127.0.0.1:5000/apidocs`

### Alternative Setup & Execution (Using Docker)

This method is recommended for a consistent and isolated development environment. It's the simplest way to run the application, provided you have Docker installed.

1.  **Prerequisite:** [Install Docker Desktop](https://www.docker.com/products/docker-desktop/) on your machine.

2.  **Run the Application:**
    Navigate to the `backend` directory in your terminal and run a single command:
    ```bash
    docker-compose up
    ```
    Docker will build the container image, install all dependencies, and start the Flask server. You can access the application at `http://localhost:5000`.

    To stop the application, press `Ctrl + C` in the terminal.

## 6. Detailed Documentation

This README provides the essential information to get the project running. For a deeper understanding of the backend's inner workings, please refer to the documents below.

*   **[📄 app/README.md](app/README.md):** A detailed breakdown of the main application module, including its internal structure and components.
*   **[🧱 DATABASE.md](docs/DATABASE.md):** The "design-first" blueprint for the database schema, detailing tables, columns, and relationships.
*   **[🐳 DOCKER_SETUP.md](docs/DOCKER_SETUP.md):** A comprehensive guide on setting up the Docker development environment.
*   **[🌊 FLOW.md](docs/FLOW.md):** An in-depth analysis of the application's request lifecycle, from the WSGI server to the database and back.
*   **[✅ database-verification.md](docs/database-verification.md):** Contains manual verification steps and `SELECT` queries to validate the database state after seeding.
*   **[🤝 CONTRIBUTING.md](docs/CONTRIBUTING.md):** Guidelines and best practices for contributing to the project.
*   **[📊 CONTRIBUTIONS_ANALYSIS.md](docs/CONTRIBUTIONS_ANALYSIS.md):** An analysis of the contributions during the project's development.

## 7. Development Workflow (Using Make)

After the initial setup, you can use the `Makefile` to streamline common development tasks.

### Available Commands

-   `make all`: Runs the full quality pipeline: `lint`, `format`, and `test`.
-   `make test`: Runs the test suite.
-   `make dependencies`: Installs or updates Python packages.
-   `make format`: Automatically formats the code.
-   `make lint`: Checks the code for style issues.
-   `make clean`: Cleans the project by removing temporary artifacts.

## 8. Contributing

Please read our [CONTRIBUTING.md](docs/CONTRIBUTING.md) file to understand our guidelines.

## 9. License

This project is licensed under the MIT License. See the `LICENSE` file for more details.

## 10. References

### Technical Documentation

- **[Flask](https://flask.palletsprojects.com/)**: The micro web framework used for the backend.
- **[SQLAlchemy](https://www.sqlalchemy.org/)**: The ORM used for database interaction.
- **[Flask-SQLAlchemy](https://flask-sqlalchemy.palletsprojects.com/)**: Integration of SQLAlchemy with Flask.
- **[Flask-Swagger-UI](https://github.com/swagger-api/swagger-ui)**: Provides the interactive API documentation.
- **[CORS (Cross-Origin Resource Sharing)](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS)**: The mechanism that makes cross-origin requests possible.

### Course Repositories

- **[PUC-Rio - Full Stack Development](https://github.com/dipucriodigital/desenvolvimento-full-stack)**
- **[PUC-Rio - Software Engineering](https://github.com/dipucriodigital/engenharia-de-software)**
