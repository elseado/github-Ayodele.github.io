
# Use an official lightweight Python image
FROM python:3.13-slim

# Set the working directory inside the container
WORKDIR /app

# Prevent Python from creating unnecessary cache files
ENV PYTHONDONTWRITEBYTECODE=1

# Display Python logs immediately
ENV PYTHONUNBUFFERED=1

# Copy dependency list first
COPY requirements.lock .

# Install application dependencies
RUN pip install --no-cache-dir --disable-pip-version-check \
    --require-hashes \
    --only-binary=:all: \
    -r requirements.lock

# Copy application source code
COPY . .

# Document the application port
EXPOSE 8000

# Start the FastAPI application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
