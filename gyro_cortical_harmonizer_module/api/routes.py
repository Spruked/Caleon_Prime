"""
API Routes: REST API endpoints using Flask.
"""
from flask import Flask, request, jsonify
import logging
from gyro_cortical_harmonizer import GyroCorticalHarmonizer
from api.healthcheck import get_health_status

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
harmonizer = GyroCorticalHarmonizer()

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify(get_health_status())

@app.route('/harmonize', methods=['POST'])
def harmonize():
    """Harmonize input data."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400
        result = harmonizer.final_alignment(data)
        return jsonify(result)
    except Exception as e:
        logger.error(f"Harmonize error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/modules', methods=['GET'])
def get_modules():
    """Get available modules."""
    # In a real system, dynamically list modules
    modules = ["ethics_overlay", "gyro_trace", "memory_vault"]
    return jsonify({"modules": modules})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
