#!/bin/bash

# Setup script for SmartRecruit platform

set -e

echo "=========================================="
echo "SmartRecruit Setup"
echo "=========================================="

# Check Docker
if ! command -v docker &> /dev/null; then
    echo "Error: Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "Error: Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f "backend/.env" ]; then
    echo "Creating backend/.env file..."
    cat > backend/.env << EOF
SECRET_KEY=$(python3 -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')
DEBUG=True
JWT_SECRET_KEY=$(python3 -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')
MONGODB_HOST=mongodb
MONGODB_PORT=27017
MONGODB_DB=smartrecruit
MONGODB_USER=admin
MONGODB_PASSWORD=password
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
EOF
    echo "✓ Created backend/.env file"
else
    echo "✓ backend/.env already exists"
fi

# Start Docker services
echo ""
echo "Starting Docker services..."
docker-compose up -d

# Wait for MongoDB to be ready
echo "Waiting for MongoDB to be ready..."
sleep 5

# Seed MongoDB
echo ""
echo "Seeding MongoDB..."
if [ -f "seed_mongodb.py" ]; then
    python3 seed_mongodb.py || echo "Warning: MongoDB seeding failed (may already be seeded)"
else
    echo "Warning: seed_mongodb.py not found"
fi

echo ""
echo "=========================================="
echo "Setup complete!"
echo "=========================================="
echo ""
echo "Access the application:"
echo "  Frontend: http://localhost:3000"
echo "  Backend API: http://localhost:8000"
echo "  API Docs: http://localhost:8000/swagger/"
echo ""
echo "To stop services: docker-compose down"
echo "To view logs: docker-compose logs -f"

