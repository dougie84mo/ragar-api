FROM python:3.12-slim

# Set environment variables for Python and Poetry
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    POETRY_VERSION=1.7.1

# Install system dependencies including CA certificates for SSL and image processing
RUN apt-get update && apt-get install -y \
    curl \
    build-essential \
    gcc \
    ca-certificates \
    libjpeg-dev \
    zlib1g-dev \
    libpng-dev \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean \
    && update-ca-certificates

# Install Poetry with specific version
RUN pip install poetry==$POETRY_VERSION

# Configure Poetry for container optimization
ENV POETRY_NO_INTERACTION=1 \
    POETRY_VENV_IN_PROJECT=1 \
    POETRY_CACHE_DIR=/tmp/poetry_cache \
    POETRY_HOME="/opt/poetry" \
    POETRY_VENV_PATH="/opt/poetry-venv"

# Set work directory
WORKDIR /app

# Copy Poetry configuration files first (for better Docker layer caching)
COPY pyproject.toml poetry.lock* ./

# Install dependencies with optimizations
RUN poetry config virtualenvs.create false \
    && poetry install --only=main --no-dev --no-root \
    && rm -rf $POETRY_CACHE_DIR

# Create non-root user for security
RUN adduser --disabled-password --gecos '' --shell /bin/bash ragar \
    && chown -R ragar:ragar /app

# Copy application code and dev scripts
COPY --chown=ragar:ragar app/ ./app/
COPY --chown=ragar:ragar dev/ ./dev/

# Create uploads directory with proper permissions
RUN mkdir -p /app/uploads/avatars && \
    chown -R ragar:ragar /app/uploads

# Switch to non-root user
USER ragar

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run the application with Poetry
CMD ["poetry", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"] 