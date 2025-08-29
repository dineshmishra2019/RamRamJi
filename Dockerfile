# Use an official Python runtime as a parent image
FROM python:3.11-slim

# Set environment variables
# 1. Prevents Python from writing .pyc files to disc
# 2. Prevents Python from buffering stdout and stderr
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Set the working directory in the container
WORKDIR /app

# Install system dependencies if needed (e.g., for postgresql client)
# RUN apt-get update && apt-get install -y ...

# Install Python dependencies
# Copy requirements first to leverage Docker cache
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application's code
COPY . .

# Expose the port the app runs on
EXPOSE 8000

# Run the application
# Use gunicorn to manage uvicorn workers for an ASGI app
CMD ["gunicorn", "chatapp.asgi:application", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000"]