# Gyro-Cortical Harmonizer - Docker Development Commands

.PHONY: help build up down restart logs shell test clean prune

# Default target
help: ## Show this help message
	@echo "Gyro-Cortical Harmonizer - Docker Commands"
	@echo ""
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-15s %s\n", $$1, $$2}'

# Build commands
build: ## Build the Docker images
	docker-compose build

build-dev: ## Build with development target
	docker-compose build --build-arg BUILD_TARGET=development

build-prod: ## Build with production target
	docker-compose build --build-arg BUILD_TARGET=production

# Runtime commands
up: ## Start all services
	docker-compose up -d

up-init: ## Start services with seed vault initialization
	docker-compose --profile init up -d

up-logs: ## Start services and show logs
	docker-compose up

down: ## Stop all services
	docker-compose down

restart: ## Restart all services
	docker-compose restart

# Development commands
dev: ## Start development environment
	docker-compose -f docker-compose.yml -f docker-compose.override.yml up

dev-build: ## Build and start development environment
	docker-compose -f docker-compose.yml -f docker-compose.override.yml up --build

shell: ## Open shell in the running container
	docker-compose exec gyro-harmonizer bash

shell-root: ## Open root shell in the running container
	docker-compose exec --user root gyro-harmonizer bash

# Testing commands
test: ## Run tests in container
	docker-compose exec gyro-harmonizer python -m pytest tests/ -v

test-cov: ## Run tests with coverage
	docker-compose exec gyro-harmonizer python -m pytest tests/ -v --cov=. --cov-report=html

# Logging and monitoring
logs: ## Show logs from all services
	docker-compose logs -f

logs-app: ## Show logs from gyro-harmonizer service
	docker-compose logs -f gyro-harmonizer

health: ## Check health of services
	docker-compose ps
	@echo ""
	@echo "Health checks:"
	docker-compose exec gyro-harmonizer curl -f http://localhost:5000/health || echo "Health check failed"

# Cleanup commands
clean: ## Remove containers and volumes
	docker-compose down -v

clean-all: ## Remove containers, volumes, and images
	docker-compose down -v --rmi all

prune: ## Prune unused Docker resources
	docker system prune -f
	docker volume prune -f

# Utility commands
status: ## Show status of all services
	docker-compose ps

images: ## List Docker images
	docker images | grep gyro

volumes: ## List Docker volumes
	docker volume ls | grep gyro

# API testing
api-health: ## Test API health endpoint
	curl -f http://localhost:5000/health

api-test: ## Test API harmonize endpoint
	curl -X POST http://localhost:5000/harmonize \
		-H "Content-Type: application/json" \
		-d '{"input": "test harmonization"}'

# Seed vault commands
init-seed: ## Initialize seed vault
	docker-compose --profile init run --rm init-seed-vault

# Production deployment
deploy: ## Deploy to production (example)
	@echo "Building production image..."
	docker-compose build --build-arg BUILD_TARGET=production
	@echo "Starting production services..."
	docker-compose up -d
	@echo "Waiting for health check..."
	sleep 10
	@echo "Checking health..."
	make health