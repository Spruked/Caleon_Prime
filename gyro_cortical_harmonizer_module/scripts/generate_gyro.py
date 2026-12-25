#!/usr/bin/env python3
"""
Generate Gyro Script
Generates gyroscopic patterns and configurations for the harmonizer.
"""

import json
import math
import random
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GyroGenerator:
    def __init__(self, config_path="gyro_config.json"):
        self.config = self._load_config(config_path)
        self.output_dir = Path("generated_gyro")
        self.output_dir.mkdir(exist_ok=True)

    def _load_config(self, config_path):
        try:
            with open(config_path, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load config: {e}")
            return {}

    def generate_gyro_pattern(self, pattern_type="spiral", size=100, complexity=0.5):
        """
        Generate a gyroscopic pattern.
        """
        logger.info(f"Generating {pattern_type} pattern with size {size}")

        if pattern_type == "spiral":
            return self._generate_spiral_pattern(size, complexity)
        elif pattern_type == "harmonic":
            return self._generate_harmonic_pattern(size, complexity)
        elif pattern_type == "resonance":
            return self._generate_resonance_pattern(size, complexity)
        else:
            return self._generate_random_pattern(size)

    def _generate_spiral_pattern(self, size, complexity):
        """Generate a spiral gyroscopic pattern."""
        pattern = []
        for i in range(size):
            angle = i * complexity * math.pi / 10
            radius = i * 0.1
            x = radius * math.cos(angle)
            y = radius * math.sin(angle)
            z = math.sin(i * complexity) * 0.5
            pattern.append({
                "index": i,
                "x": round(x, 3),
                "y": round(y, 3),
                "z": round(z, 3),
                "magnitude": round(math.sqrt(x**2 + y**2 + z**2), 3),
                "phase": round(angle, 3)
            })
        return pattern

    def _generate_harmonic_pattern(self, size, complexity):
        """Generate a harmonic oscillation pattern."""
        pattern = []
        for i in range(size):
            t = i * 0.1
            x = math.sin(t) * complexity
            y = math.cos(t * 1.5) * complexity
            z = math.sin(t * 2) * complexity * 0.5
            pattern.append({
                "index": i,
                "x": round(x, 3),
                "y": round(y, 3),
                "z": round(z, 3),
                "frequency": round(complexity, 2),
                "amplitude": round(math.sqrt(x**2 + y**2 + z**2), 3)
            })
        return pattern

    def _generate_resonance_pattern(self, size, complexity):
        """Generate a resonance pattern."""
        pattern = []
        base_freq = complexity * 10
        for i in range(size):
            t = i * 0.05
            # Create resonance by combining multiple frequencies
            x = sum(math.sin(t * base_freq * (j+1)) / (j+1) for j in range(3))
            y = sum(math.cos(t * base_freq * (j+1) * 1.1) / (j+1) for j in range(3))
            z = sum(math.sin(t * base_freq * (j+1) * 1.2) / (j+1) for j in range(3))
            pattern.append({
                "index": i,
                "x": round(x, 3),
                "y": round(y, 3),
                "z": round(z, 3),
                "resonance_factor": round(complexity, 2),
                "energy": round((x**2 + y**2 + z**2) * complexity, 3)
            })
        return pattern

    def _generate_random_pattern(self, size):
        """Generate a random pattern."""
        pattern = []
        for i in range(size):
            pattern.append({
                "index": i,
                "x": round(random.uniform(-1, 1), 3),
                "y": round(random.uniform(-1, 1), 3),
                "z": round(random.uniform(-1, 1), 3),
                "random_factor": round(random.random(), 3)
            })
        return pattern

    def save_pattern(self, pattern, filename):
        """Save pattern to JSON file."""
        filepath = self.output_dir / f"{filename}.json"
        with open(filepath, "w") as f:
            json.dump({
                "metadata": {
                    "generated_by": "generate_gyro.py",
                    "pattern_type": filename.split('_')[0],
                    "size": len(pattern),
                    "timestamp": json.dumps(None)  # Will be set by JSON
                },
                "data": pattern
            }, f, indent=2)
        logger.info(f"Saved pattern to {filepath}")
        return filepath

    def generate_philosophical_gyro(self, philosopher="kant"):
        """
        Generate gyro pattern inspired by philosophical principles.
        """
        # Map philosophers to pattern characteristics
        philosopher_patterns = {
            "kant": {"type": "harmonic", "complexity": 0.7, "size": 200},
            "hume": {"type": "resonance", "complexity": 0.5, "size": 150},
            "spinoza": {"type": "spiral", "complexity": 0.8, "size": 180},
            "locke": {"type": "harmonic", "complexity": 0.6, "size": 160},
            "taleb": {"type": "resonance", "complexity": 0.9, "size": 120},
            "gladwell": {"type": "spiral", "complexity": 0.4, "size": 140}
        }

        if philosopher not in philosopher_patterns:
            logger.warning(f"Unknown philosopher: {philosopher}")
            return None

        params = philosopher_patterns[philosopher]
        pattern = self.generate_gyro_pattern(
            params["type"],
            params["size"],
            params["complexity"]
        )
        return self.save_pattern(pattern, f"{philosopher}_gyro")

def main():
    import argparse

    parser = argparse.ArgumentParser(description="Generate Gyroscopic Patterns")
    parser.add_argument("--type", choices=["spiral", "harmonic", "resonance", "random"],
                       default="spiral", help="Pattern type")
    parser.add_argument("--size", type=int, default=100, help="Pattern size")
    parser.add_argument("--complexity", type=float, default=0.5, help="Pattern complexity")
    parser.add_argument("--philosopher", help="Generate pattern for philosopher")
    parser.add_argument("--output", help="Output filename")

    args = parser.parse_args()

    generator = GyroGenerator()

    if args.philosopher:
        result = generator.generate_philosophical_gyro(args.philosopher)
        if result:
            print(f"Generated philosophical gyro for {args.philosopher}: {result}")
    else:
        pattern = generator.generate_gyro_pattern(args.type, args.size, args.complexity)
        filename = args.output or f"{args.type}_pattern"
        result = generator.save_pattern(pattern, filename)
        print(f"Generated pattern: {result}")

if __name__ == "__main__":
    main()
