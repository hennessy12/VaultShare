#!/bin/bash

set -e

echo "=========================================="
echo "Deploying Cryptic on EC2"
echo "=========================================="

# Update system
echo "Updating system packages..."
sudo yum update -y

# Install Docker
echo "Installing Docker..."
sudo yum install -y docker
sudo service docker start
sudo usermod -a -G docker ec2-user

# Install Docker Compose
echo "Installing Docker Compose..."
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Start Docker if not running
sudo service docker start

# Build and start services
echo "Building and starting services..."
sudo /usr/local/bin/docker-compose up -d --build

echo ""
echo "=========================================="
echo "✓ Deployment Complete!"
echo "=========================================="
echo ""
echo "Services are starting (wait ~30 seconds for full startup)..."
echo ""
echo "Check status:"
echo "  sudo docker-compose ps"
echo ""
echo "View logs:"
echo "  sudo docker-compose logs -f"
echo ""
echo "Test API Gateway:"
echo "  curl http://localhost:8000/health"
