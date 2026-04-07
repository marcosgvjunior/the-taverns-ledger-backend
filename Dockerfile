# 1. Base Image: Start from an official Python slim image matching your local environment.
# "slim" means it's a minimal version, making our final image smaller.
FROM python:3.12-slim

# 2. Set Environment Variables:
# - Prevents Python from writing .pyc files.
# - Ensures Python output is sent straight to the terminal without buffering.
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# 3. Set Working Directory:
# Create a directory inside the container to hold our application code.
WORKDIR /app

# 4. Install Dependencies:
# Copy the requirements file first and install dependencies.
# This step is cached by Docker. If requirements.txt doesn't change, Docker
# won't re-run this step on subsequent builds, speeding things up.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy Application Code:
# Copy the rest of the backend source code into the working directory.
# The .dockerignore file will prevent venv, __pycache__, etc., from being copied.
COPY . .

# 6. Expose Port:
# Inform Docker that the application inside the container will listen on port 5000.
EXPOSE 5000

# 7. Define Run Command:
# The command to execute when the container starts.
# We use --host=0.0.0.0 to make the server accessible from outside the container.
# Flask's debug mode will be active, providing live reloading.
CMD ["flask", "run", "--host=0.0.0.0"]
