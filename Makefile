.PHONY: help install dev test test-cov lint format clean docker-build docker-up docker-down run

help:
	@echo "Turn Engine - Available Commands"
	@echo "=================================="
	@echo "install      - Install dependencies"
	@echo "dev          - Run development server"
	@echo "test         - Run tests"
	@echo "test-cov     - Run tests with coverage"
	@echo "lint         - Run linting"
	@echo "format       - Format code"
	@echo "clean        - Clean up generated files"
	@echo "docker-build - Build Docker image"
	@echo "docker-up    - Start Docker Compose services"
	@echo "docker-down  - Stop Docker Compose services"
	@echo "run          - Run the application"

install:
	pip install -r requirements.txt

dev:
	uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

test:
	pytest tests/ -v

test-cov:
	pytest tests/ --cov=src --cov-report=html --cov-report=term

lint:
	@echo "Linting not configured yet. Install flake8 or ruff for linting."

format:
	@echo "Formatting not configured yet. Install black for formatting."

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage

docker-build:
	docker build -t turn-engine .

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f turn-engine

run:
	python -m uvicorn src.main:app --host 0.0.0.0 --port 8000

