# Gyro-Cortical Harmonizer

A sophisticated AI system that integrates philosophical reasoning frameworks with real-time signal processing to make ethically-aligned decisions. The system harmonizes multiple cognitive modules through a gyroscopic decision-making process, ensuring philosophical consensus before action dispatch.

## 🌟 Features

- **Philosophical Integration**: Incorporates 9+ philosophical frameworks (Kant, Hume, Spinoza, Taleb, etc.) for ethical decision-making
- **Multi-Module Architecture**: Ethics overlay, gyroscopic tracing, and memory vault components
- **Real-time Signal Processing**: Harmonic loop processing with drift calculation and resonance analysis
- **REST API**: Flask-based API with health monitoring and harmonization endpoints
- **Containerized Deployment**: Docker support with docker-compose orchestration
- **Comprehensive Testing**: Unit tests for all core components
- **Audit Logging**: Complete decision traceability and system monitoring

## 🏗️ Architecture

```
Gyro-Cortical Harmonizer
├── Core Components
│   ├── Harmonic Loop - Decision resolution with ethical escalation
│   ├── Signal Translator - Standardized signal normalization
│   └── Vault Hooks - Decision audit logging
├── Specialized Modules
│   ├── Ethics Overlay - Moral evaluation and flagging
│   ├── Gyro Trace - System monitoring and drift tracking
│   └── Memory Vault - Persistent decision storage
├── Seed Vault
│   ├── Kantian Logic - Deontological reasoning
│   ├── Empirical Logic - Hume/Locke evidence-based reasoning
│   ├── Rationalist Logic - Spinoza deductive reasoning
│   ├── Antifragile Logic - Taleb uncertainty management
│   ├── Sociological Logic - Gladwell tipping point analysis
│   ├── Deductive/Inductive Logic - Formal reasoning frameworks
│   └── Monotonic/Non-monotonic Logic - Reasoning consistency
└── API Layer
    ├── Health Check - System monitoring endpoint
    └── Harmonization - Decision processing endpoint
```

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Docker (optional, for containerized deployment)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/Spruked/gyro_cortical_harmonizer_module.git
   cd gyro_cortical_harmonizer_module
   ```

2. **Choose your deployment method:**

#### Option A: Docker Deployment (Recommended)
```bash
# Quick start with Docker Compose
make build && make up

# Or manually:
docker-compose up --build -d

# Check health
curl http://localhost:5000/health
```

#### Option B: Local Python Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Run the system
python main.py --api
```

### Docker Commands

The project includes a comprehensive Docker setup with Makefile for easy management:

```bash
# Development
make dev              # Start development environment
make dev-build        # Build and start development
make shell           # Open container shell
make test            # Run tests in container

# Production
make build           # Build production images
make up              # Start production services
make deploy          # Full production deployment

# Maintenance
make logs            # View logs
make health          # Check service health
make clean           # Clean up containers
make prune           # Prune unused resources
```

### Environment Configuration

Create a `.env` file for custom configuration:

```bash
# Copy example environment
cp .env.example .env

# Edit as needed
API_PORT=5000
LOG_LEVEL=INFO
```

## 📡 API Usage

### Health Check
```bash
curl http://localhost:5000/health
```

### Harmonization Request
```bash
curl -X POST http://localhost:5000/harmonize \
  -H "Content-Type: application/json" \
  -d '{"input": "decision_context"}'
```

### Response Format
```json
{
  "final_verdict": "escalate",
  "verdict_type": "philosophical_consensus",
  "glyph_resonance": "Stable",
  "drift_score": 0.002,
  "phonatory_dispatch": true,
  "seed_logic_applied": ["Kant", "Hume", "Spinoza"],
  "certainty": 0.85,
  "timestamp": 1761211799.358,
  "signal_map": {...}
}
```

## 🧪 Testing

Run the complete test suite:
```bash
python -m pytest tests/ -v
```

Run specific test categories:
```bash
python -m pytest tests/test_core.py -v
python -m pytest tests/test_api.py -v
python -m pytest tests/test_modules.py -v
```

## ⚙️ Configuration

The system uses `gyro_config.json` for configuration:

```json
{
  "tolerance_window": 0.05,
  "resonance_threshold": 0.8,
  "max_drift_cycles": 10,
  "seed_vault_path": "seed_vault_json/",
  "log_level": "INFO",
  "api_port": 5000
}
```

## 📊 Monitoring & Logs

- **System Logs**: `logs/` directory with component-specific log files
- **Audit Trail**: `gyro_cortical_harmonizer_audit.log` for decision tracking
- **Health Metrics**: CPU, memory, and disk usage monitoring
- **Gyro Trace**: System drift and resonance tracking

## 🔧 Development

### Project Structure
```
gyro_cortical_harmonizer_module/
├── api/                    # Flask API endpoints
├── core/                   # Core processing components
├── modules/                # Specialized processing modules
├── scripts/                # Utility scripts
├── seed_vault_json/        # Philosophical seed frameworks
├── tests/                  # Unit test suite
├── docs/                   # Documentation
├── dashboards/             # Monitoring dashboards
└── logs/                   # System logs
```

### Adding New Seed Logic

1. Create seed JSON file in `seed_vault_json/`
2. Implement evaluation method in `GyroCorticalHarmonizer`
3. Update `_evaluate_seed()` routing logic

### Extending Modules

1. Create new module in `modules/`
2. Implement `get_signal()` method
3. Add to harmonizer initialization
4. Update signal translator

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Philosophical frameworks inspired by major thinkers in ethics and reasoning
- Signal processing concepts from cognitive science and AI research
- Containerization best practices from modern DevOps methodologies

## 📞 Support

For questions or issues:
- Open an issue on GitHub
- Check the [API documentation](docs/API.md)
- Review the [integration guide](docs/INTEGRATION_GUIDE.md)

---

*Harmonizing philosophy with technology for ethically-aligned AI decisions.*
