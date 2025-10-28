#!/bin/bash
# Startup script for Siyi Camera Streaming Application

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}Starting Siyi Camera Streaming Application${NC}"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Virtual environment not found. Creating...${NC}"
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

# Check if .env exists
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}.env file not found. Creating from .env.example...${NC}"
    cp .env.example .env
    echo -e "${YELLOW}Please edit .env file with your settings${NC}"
fi

# Check camera connectivity
CAMERA_IP=$(grep CAMERA_IP .env | cut -d '=' -f2)
echo -e "${YELLOW}Checking camera connectivity at ${CAMERA_IP}...${NC}"

if ping -c 1 -W 2 $CAMERA_IP > /dev/null 2>&1; then
    echo -e "${GREEN}Camera is reachable${NC}"
else
    echo -e "${RED}Warning: Cannot reach camera at ${CAMERA_IP}${NC}"
    echo -e "${YELLOW}Please check network connection and camera IP${NC}"
fi

# Start application
echo -e "${GREEN}Starting Flask application...${NC}"
echo -e "${YELLOW}Access the interface at: http://localhost:5000${NC}"
echo -e "${YELLOW}Press Ctrl+C to stop${NC}"

# Use gunicorn for production or flask for development
if command -v gunicorn &> /dev/null; then
    gunicorn --bind 0.0.0.0:5000 --workers 2 --threads 4 --timeout 120 app:app
else
    python3 app.py
fi
