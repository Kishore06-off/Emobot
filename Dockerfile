# Emobot Deployment Configuration
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV EMOTION_DB_PATH=/app/data/emobot.db
ENV EMOTION_LOG_LEVEL=INFO
ENV EMOTION_MAX_MEMORY=512
ENV EMOTION_RATE_LIMIT=100

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Set work directory
WORKDIR /app

# Copy requirements first for better caching
COPY emobot/requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY emobot/ ./emobot/
COPY frontend/ ./frontend/
COPY main.py .
COPY README.md .

# Create data directory
RUN mkdir -p /app/data

# Create non-root user for security
RUN useradd --create-home --shell /bin/bash emobot && \
    chown -R emobot:emobot /app
USER emobot

# Expose ports
EXPOSE 8000 3000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Start command
CMD ["python", "main.py"]
