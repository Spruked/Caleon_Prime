# Multi-stage build for optimized production image
FROM python:3.11-slim as base

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create a non-root user
RUN useradd --create-home --shell /bin/bash app \
    && chown -R app:app /app

# Production stage
FROM base as production

# Copy requirements first for better caching
COPY --chown=app:app requirements.txt .

# Install Python dependencies
USER app
RUN pip install --no-cache-dir --user -r requirements.txt

# Copy project files
COPY --chown=app:app . .

# Create necessary directories
RUN mkdir -p logs generated_gyro

# Set environment variables
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV PATH="/home/app/.local/bin:${PATH}"

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# Run the application
CMD ["python", "main.py", "--mode", "api"]

# Development stage (optional)
FROM base as development

# Install development dependencies
COPY --chown=app:app requirements.txt .
USER app
RUN pip install --no-cache-dir --user -r requirements.txt && \
    pip install --no-cache-dir --user pytest pytest-cov black flake8

# Copy project files
COPY --chown=app:app . .

# Set environment variables
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV PATH="/home/app/.local/bin:${PATH}"

# Expose port
EXPOSE 5000

# Default command for development
CMD ["python", "main.py", "--api"]
