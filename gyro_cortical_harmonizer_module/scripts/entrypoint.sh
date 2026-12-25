#!/bin/bash

# Gyro-Cortical Harmonizer Entrypoint Script
# Sets up environment and starts the application

set -e  # Exit on any error

echo "Starting Gyro-Cortical Harmonizer..."

# Set Python path
export PYTHONPATH=/app:$PYTHONPATH

# Create necessary directories
mkdir -p logs
mkdir -p seed_vault_json

# Run initialization if needed
if [ ! -f seed_vault_json/vault_manifest.json ]; then
    echo "Initializing seed vault..."
    python scripts/init_seed_vault.py
fi

# Wait for any dependencies (if using external services)
# Add health checks here if needed

# Determine mode
MODE=${MODE:-api}  # Default to API mode

echo "Starting in $MODE mode..."

if [ "$MODE" = "api" ]; then
    # Start API server
    exec python main.py --mode api
elif [ "$MODE" = "cli" ]; then
    # Start CLI
    exec python main.py --mode cli
else
    echo "Unknown mode: $MODE. Use 'api' or 'cli'"
    exit 1
fi
