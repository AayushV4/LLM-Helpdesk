.PHONY: help install dev-install test test-cov lint format clean run docker-build docker-up migrate setup

# Default target
.DEFAULT_GOAL := help

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Install production dependencies
	pip install -r requirements.txt

dev-install: ## Install development dependencies
	pip install -r requirements.txt
	pre-commit install

setup: ## Setup project (install deps + init data)
	pip install -r requirements.txt
	python scripts/setup_data.py
	@echo "✅ Setup complete! Run 'make run' to start the application"

test: ## Run tests
	pytest tests/ -v

test-cov: ## Run tests with coverage
	pytest tests/ -v --cov=app --cov-report=html --cov-report=term
	@echo "Coverage report generated in htmlcov/index.html"

test-integration: ## Run integration tests
	pytest tests/integration/ -v

test-load: ## Run load tests
	locust -f tests/load_test.py --headless -u 10 -r 2 -t 30s

lint: ## Run linters
	@echo "Running flake8..."
	flake8 app/ config/ tests/ --max-line-length=100
	@echo "Running mypy..."
	mypy app/ config/ --ignore-missing-imports
	@echo "Checking import order..."
	isort --check-only app/ config/ tests/

format: ## Format code with black and isort
	@echo "Formatting with black..."
	black app/ config/ tests/ dashboards/ scripts/
	@echo "Sorting imports..."
	isort app/ config/ tests/ dashboards/ scripts/
	@echo "✅ Code formatted!"

clean: ## Clean up generated files
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name ".coverage" -delete 2>/dev/null || true
	@echo "✅ Cleaned up!"

run-api: ## Run API server
	python -m app.api.main

run-chat: ## Run chat interface
	streamlit run dashboards/chat_interface.py

run-dashboard: ## Run analytics dashboard
	streamlit run dashboards/main_dashboard.py --server.port 8502

run: ## Run all services (requires multiple terminals)
	@echo "Starting all services..."
	@echo "Open new terminals and run:"
	@echo "  1. make run-api"
	@echo "  2. make run-chat"
	@echo "  3. make run-dashboard"
	@echo ""
	@echo "Or use: ./scripts/run_local.sh"

docker-build: ## Build Docker image
	docker build -t llm-helpdesk:latest .

docker-up: ## Start services with Docker Compose
	docker-compose up -d

docker-down: ## Stop Docker Compose services
	docker-compose down

docker-logs: ## View Docker Compose logs
	docker-compose logs -f

migrate-create: ## Create a new database migration
	@read -p "Enter migration name: " name; \
	alembic revision --autogenerate -m "$$name"

migrate-up: ## Run database migrations
	alembic upgrade head

migrate-down: ## Rollback last migration
	alembic downgrade -1

migrate-history: ## Show migration history
	alembic history

db-init: ## Initialize database
	python scripts/setup_data.py

db-reset: ## Reset database (WARNING: deletes all data)
	@read -p "Are you sure? This will delete all data! (y/N): " confirm; \
	if [ "$$confirm" = "y" ]; then \
		rm -f data/helpdesk.db; \
		rm -rf data/vector_db; \
		python scripts/setup_data.py; \
		echo "✅ Database reset complete!"; \
	else \
		echo "Cancelled."; \
	fi

check: lint test ## Run all checks (lint + test)

ci: lint test-cov ## Run CI pipeline locally

pre-commit: format lint ## Run pre-commit checks

init-env: ## Initialize .env file from example
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "✅ Created .env file. Please edit it with your configuration."; \
	else \
		echo "⚠️  .env file already exists"; \
	fi

redis-start: ## Start Redis in Docker (for development)
	docker run -d --name llm-helpdesk-redis -p 6379:6379 redis:7-alpine

redis-stop: ## Stop Redis container
	docker stop llm-helpdesk-redis && docker rm llm-helpdesk-redis

logs: ## Tail application logs
	tail -f logs/*.log

health: ## Check service health
	@echo "Checking API health..."
	@curl -s http://localhost:8000/health | python -m json.tool || echo "❌ API not running"

metrics: ## View Prometheus metrics
	@curl -s http://localhost:8000/metrics

version: ## Show application version
	@python -c "from config.settings import settings; print(f'Version: {settings.app_version}')"

info: ## Show application info
	@echo "Application: $(shell python -c 'from config.settings import settings; print(settings.app_name)')"
	@echo "Version: $(shell python -c 'from config.settings import settings; print(settings.app_version)')"
	@echo "Environment: $(shell python -c 'from config.settings import settings; print(settings.environment)')"
	@echo "Python: $(shell python --version)"
