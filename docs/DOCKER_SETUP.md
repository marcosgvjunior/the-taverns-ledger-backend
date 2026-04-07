# Docker Development Environment Setup Guide

This guide details how to set up and run the backend development environment using Docker and Docker Compose. Using Docker ensures a consistent and isolated environment for all developers.

## 1. Docker Installation (Ubuntu/Debian-based)

The first step is to install Docker Engine and Docker Compose on your machine. The recommended method for Ubuntu is to use Docker's official repository.

- **Official Documentation:** [Install Docker Engine on Ubuntu](https://docs.docker.com/engine/install/ubuntu/)

### Recommended Installation Commands for Ubuntu

This is a comprehensive command sequence that includes best practices like checking service status before acting.

```bash
# 1. Update your existing list of packages
sudo apt update

# 2. (Recommended) Upgrade existing packages to their latest versions
sudo apt upgrade -y

# 3. Install prerequisites to allow 'apt' to use a repository over HTTPS
sudo apt install -y apt-transport-https ca-certificates curl software-properties-common

# 4. Add Docker's official GPG key for package verification
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

# 5. Set up the Docker 'stable' repository
echo "deb [arch=amd64 signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# 6. Update the package list again to include Docker packages
sudo apt update

# 7. Install the latest version of Docker Engine and Docker Compose plugin
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# 8. Verify that the Docker service is running
# The installer usually starts it automatically.
sudo systemctl status docker

# 9. (If not active) Start the Docker service
sudo systemctl start docker

# 10. (Important) Enable Docker to start automatically on boot
sudo systemctl enable docker

# 11. Verify the installation by checking the version
sudo docker --version
```

### Security Note: `sudo` vs. the `docker` Group

By default, Docker commands require administrator privileges (`sudo`). A common practice for personal development machines is to add your user to the `docker` group to avoid typing `sudo` repeatedly.

**However, this has significant security implications.** Granting a user access to the `docker` group is equivalent to giving them passwordless `root` access to the host machine.

**Project Decision:** To maintain a stricter security posture, this project has decided **not** to use the `docker` group shortcut. **All `docker` and `docker-compose` commands MUST be prefixed with `sudo`.**

## 2. Configuration Files

Three files were added to the `backend/` directory to manage the Docker environment.

### `Dockerfile`

This file is a blueprint that defines the steps to build our application's container image.

```dockerfile
# Use the official Python 3.12 slim image as a base.
FROM python:3.12-slim

# Set the working directory inside the container.
WORKDIR /app

# Copy the dependency file into the container.
COPY requirements.txt .

# Install the dependencies without caching.
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire backend codebase into the container's working directory.
COPY . .

# Set environment variable to prevent Python from writing .pyc files.
ENV PYTHONDONTWRITEBYTECODE 1

# Expose port 5000 so the container can accept connections.
EXPOSE 5000

# The command that will run when the container starts.
CMD ["flask", "run", "--host=0.0.0.0"]
```

### `docker-compose.yml`

This file orchestrates the execution of our application. It uses the `Dockerfile` to build the image and defines how the container should run (ports, volumes, etc.).

```yaml
# Define the services (containers) that make up the application.
services:
  # The name of our service.
  backend:
    # Build the image from the Dockerfile in the current directory.
    build:
      context: .
    # Map port 5000 on the host to port 5000 in the container.
    ports:
      - "5000:5000"
    # Sync the current host directory with the /app directory in the container.
    # This enables live-reloading of the code.
    volumes:
      - .:/app
```

### `.dockerignore`

This file acts like a `.gitignore` but for the Docker build process. It specifies files and folders that should not be copied into the container image, keeping it lean and optimized.

```
# Ignore virtual environment
venv/

# Ignore Python caches
__pycache__/

# Ignore IDE-specific settings
.vscode/
.idea/
```

## 3. How to Run the Environment

With Docker installed and the configuration files in place, follow these steps:

1.  Open a terminal.
2.  Navigate to the backend directory:
    ```bash
    cd backend/
    ```
3.  Run Docker Compose using `sudo`. The `--build` flag is recommended for the first time or after changing the `Dockerfile`.
    ```bash
    sudo docker-compose up --build
    ```
    For subsequent runs, you can simply use:
    ```bash
    sudo docker-compose up
    ```

The Docker container will start, and the Flask server will be accessible at [http://localhost:5000](http://localhost:5000). You can test the API by visiting the auto-generated documentation at **[http://localhost:5000/apidocs](http://localhost:5000/apidocs)**.

To stop the server, press `Ctrl+C` in the terminal where it is running.

To stop and remove the containers, network, and volumes, run:
```bash
sudo docker-compose down
```

## 4. Docker Architecture Diagram

The `docker-compose.yml` file configures the setup illustrated by the diagram below:

```mermaid
graph TD
    subgraph Host Machine
        A[Browser on <br> localhost:5000]
        B(./backend code files)
    end

    subgraph Docker
        subgraph Container
            C(Flask Server on port 5000)
            D(/app code files)
        end
    end

    A -- Port Mapping --o C
    B -- Live Volume Sync --o D
```

- **Port Mapping:** Requests sent to `localhost:5000` on your machine are forwarded to port `5000` inside the container where the Flask app is listening.
- **Live Volume Sync:** The `backend/` directory on your machine is mirrored inside the container at `/app`. Any changes you make to the code are instantly reflected inside the container, enabling live-reloading.
