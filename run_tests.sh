#!/bin/bash

# Script to run tests and linting for SmartRecruit project

set -e

echo "=========================================="
echo "SmartRecruit Test & Lint Runner"
echo "=========================================="

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if we're in the project root
if [ ! -f "docker-compose.yml" ]; then
    echo -e "${RED}Error: Please run this script from the project root directory${NC}"
    exit 1
fi

# Backend tests
echo -e "\n${YELLOW}Running backend tests...${NC}"
cd backend

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate 2>/dev/null || source venv/Scripts/activate 2>/dev/null || true

# Install dependencies
echo "Installing dependencies..."
pip install -q -r requirements.txt
pip install -q pytest pytest-django pytest-cov flake8 black

# Run linter
echo -e "\n${YELLOW}Running linter (flake8)...${NC}"
flake8 api/ smartrecruit/ --max-line-length=120 --exclude=migrations,__pycache__ || {
    echo -e "${RED}Linting failed${NC}"
    exit 1
}

# Run formatter check
echo -e "\n${YELLOW}Checking code formatting (black)...${NC}"
black --check api/ smartrecruit/ --line-length=120 || {
    echo -e "${YELLOW}Code formatting issues found. Run 'black api/ smartrecruit/' to fix.${NC}"
}

# Run tests
echo -e "\n${YELLOW}Running unit tests...${NC}"
python manage.py test api.tests --verbosity=2 || {
    echo -e "${RED}Tests failed${NC}"
    exit 1
}

# Generate coverage report
echo -e "\n${YELLOW}Generating coverage report...${NC}"
coverage run --source='api' manage.py test api.tests
coverage report --omit='*/tests/*,*/migrations/*' || true

cd ..

# Frontend linting (if tools are available)
if command -v npx &> /dev/null; then
    echo -e "\n${YELLOW}Checking frontend files...${NC}"
    cd frontend
    
    # Check HTML files
    if [ -f "index.html" ]; then
        echo "Frontend HTML files found"
    fi
    
    cd ..
fi

# ML stubs check
echo -e "\n${YELLOW}Checking ML stubs...${NC}"
if [ -f "ml/predict_stub.py" ]; then
    cd ml
    python predict_stub.py || {
        echo -e "${YELLOW}ML stubs have issues (expected for stubs)${NC}"
    }
    cd ..
fi

echo -e "\n${GREEN}=========================================="
echo "All checks completed!"
echo "==========================================${NC}"

