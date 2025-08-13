# BleBluBla GenAI Pipeline - Development Commands

.PHONY: help install install-dev test test-cov lint format clean setup

# Default target
help:
	@echo "Available commands:"
	@echo "  setup        - Set up development environment"
	@echo "  install      - Install production dependencies"
	@echo "  install-dev  - Install development dependencies"
	@echo "  test         - Run tests"
	@echo "  test-cov     - Run tests with coverage"
	@echo "  lint         - Run linting (flake8, mypy)"
	@echo "  format       - Format code (black, isort)"
	@echo "  clean        - Clean up build artifacts"

# Environment setup
setup: clean install-dev
	@echo "✅ Development environment ready!"

install:
	pip install -r requirements/base.txt

install-dev:
	pip install -r requirements/dev.txt
	pip install -e .

# Testing
test:
	pytest tests/ -v

test-cov:
	pytest tests/ --cov=src --cov-report=html --cov-report=term-missing

test-unit:
	pytest tests/ -m "unit" -v

test-integration:
	@echo "🧪 Running integration suite (real AWS services if credentials & OPENSEARCH_HOST are present)..."
	@if [ -f .env ]; then \
	    echo "ℹ️  Loading environment from .env"; \
	    export $$(grep -vE '^\s*#' .env | sed -E 's/^\s*([A-Za-z_0-9]+)\s*=\s*(.*)\s*$$/\1="\2"/' | xargs); \
	fi; \
	pytest -m integration --no-cov -v ; \
	status=$$? ; \
	if [ $$status -eq 0 ]; then \
	    echo "✅ Integration tests passed"; \
	elif [ $$status -eq 5 ]; then \
	    echo "ℹ️  Integration tests skipped (no AWS creds / env)"; \
	else \
	    exit $$status ; \
	fi

# Code quality
lint:
	flake8 src/ tests/
	mypy src/

format:
	black src/ tests/
	isort src/ tests/

format-check:
	black --check src/ tests/
	isort --check-only src/ tests/

# Cleanup
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf .coverage
	rm -rf htmlcov/
	find . -type d -name __pycache__ -delete
	find . -name "*.pyc" -delete

# Pipeline testing (requires AWS credentials)
test-pipeline-local:
	@echo "🧪 Testing embeddings pipeline locally..."
	cd src && python -m embeddings.embeddings_pipeline

# Terraform operations
tf-init:
	cd terraform/envs/dev && terraform init

tf-plan:
	cd terraform/envs/dev && terraform plan

tf-apply:
	cd terraform/envs/dev && terraform apply

tf-destroy:
	cd terraform/envs/dev && terraform destroy

# Docker operations (future)
docker-build:
	docker build -t bleblubla-genai:latest .

docker-test:
	docker run --rm bleblubla-genai:latest pytest

# Documentation
docs:
	cd docs && make html

docs-serve:
	cd docs/_build/html && python -m http.server 8000