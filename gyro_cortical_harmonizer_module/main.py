"""
Main Entry Point: Starts the Gyro-Cortical Harmonizer system.
"""
import argparse
import logging
from gyro_cortical_harmonizer import GyroCorticalHarmonizer
from api.routes import app

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def start_cli():
    """Start CLI mode."""
    harmonizer = GyroCorticalHarmonizer()
    print("[GyroCorticalHarmonizer] CLI mode. Enter JSON input or 'exit' to quit.")
    while True:
        try:
            user_input = input("Input> ")
            if user_input.strip().lower() == "exit":
                break
            import json
            all_inputs = json.loads(user_input)
            output = harmonizer.final_alignment(all_inputs)
            print(json.dumps(output))
        except Exception as e:
            print(f"[Error] {e}")

def start_api():
    """Start API mode."""
    logger.info("Starting API server on port 5000")
    app.run(debug=True, host='0.0.0.0', port=5000)

def main():
    parser = argparse.ArgumentParser(description="Gyro-Cortical Harmonizer")
    parser.add_argument('--mode', choices=['cli', 'api'], default='cli', help='Run mode')
    args = parser.parse_args()

    if args.mode == 'api':
        start_api()
    else:
        start_cli()

if __name__ == "__main__":
    main()
