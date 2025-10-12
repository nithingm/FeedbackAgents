#!/bin/bash

# Quick Start Script for Turn Engine
# This script sets up and runs Turn Engine locally

set -e

echo "========================================="
echo "Turn Engine - Quick Start"
echo "========================================="
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo ""
    echo "⚠️  IMPORTANT: Please edit .env and add your API keys:"
    echo "   - OPENAI_API_KEY"
    echo "   - TURN_API_KEY"
    echo ""
    read -p "Press Enter after you've updated .env..."
fi

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    echo "   Visit: https://docs.docker.com/get-docker/"
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    echo "   Visit: https://docs.docker.com/compose/install/"
    exit 1
fi

echo "✅ Docker and Docker Compose are installed"
echo ""

# Load environment variables
source .env

# Check if required variables are set
if [ -z "$OPENAI_API_KEY" ] || [ "$OPENAI_API_KEY" = "your_openai_api_key_here" ]; then
    echo "❌ OPENAI_API_KEY is not set in .env"
    exit 1
fi

if [ -z "$TURN_API_KEY" ] || [ "$TURN_API_KEY" = "your_secure_api_key_here" ]; then
    echo "❌ TURN_API_KEY is not set in .env"
    exit 1
fi

echo "✅ Environment variables are configured"
echo ""

# Start services
echo "Starting Turn Engine services..."
docker-compose up -d

echo ""
echo "Waiting for services to be ready..."
sleep 5

# Check health
echo "Checking service health..."
for i in {1..10}; do
    if curl -s http://localhost:8000/healthz > /dev/null 2>&1; then
        echo "✅ Turn Engine is healthy!"
        break
    fi
    if [ $i -eq 10 ]; then
        echo "❌ Turn Engine failed to start. Check logs with: docker-compose logs turn-engine"
        exit 1
    fi
    echo "   Waiting... ($i/10)"
    sleep 2
done

echo ""
echo "========================================="
echo "✅ Turn Engine is running!"
echo "========================================="
echo ""
echo "API Endpoints:"
echo "  - Health Check: http://localhost:8000/healthz"
echo "  - API Docs:     http://localhost:8000/docs"
echo "  - Turn API:     http://localhost:8000/turn"
echo ""
echo "Example API Call:"
echo "  curl -X POST http://localhost:8000/turn \\"
echo "    -H \"X-Api-Key: $TURN_API_KEY\" \\"
echo "    -H \"Content-Type: application/json\" \\"
echo "    -d '{\"session_id\": \"test-1\", \"customer_id\": \"cust-1\", \"user_message\": \"start\"}'"
echo ""
echo "View Logs:"
echo "  docker-compose logs -f turn-engine"
echo ""
echo "Stop Services:"
echo "  docker-compose down"
echo ""
echo "Run Example Session:"
echo "  bash example_session.sh"
echo ""
echo "========================================="

