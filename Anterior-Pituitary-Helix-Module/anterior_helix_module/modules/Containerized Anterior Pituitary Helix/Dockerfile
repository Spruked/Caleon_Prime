FROM python:3.10-slim

# Set work directory
WORKDIR /app

# Copy source code
COPY . /app

# Install dependencies if requirements.txt exists
RUN if [ -f requirements.txt ]; then pip install --no-cache-dir -r requirements.txt; fi

# Set environment variable for unbuffered output
ENV PYTHONUNBUFFERED=1

# Default command
CMD ["python", "main.py"]
