#!/bin/bash

set -e

echo "=========================================="
echo "Deploying Cryptic to EC2"
echo "=========================================="

# Read connection info
if [ ! -f connection-info.txt ]; then
    echo "Error: connection-info.txt not found!"
    echo "Please run create-ec2.sh first."
    exit 1
fi

PUBLIC_IP=$(grep "Public IP:" connection-info.txt | awk '{print $3}')
KEY_FILE="cryptic-key.pem"

if [ ! -f "$KEY_FILE" ]; then
    echo "Error: SSH key not found at $KEY_FILE"
    exit 1
fi

echo "Connecting to EC2 instance: $PUBLIC_IP"
echo ""

# Wait for SSH to be available
echo "Waiting for SSH to be available (30 seconds)..."
sleep 30

# Test SSH connection
echo "Testing SSH connection..."
ssh -i "$KEY_FILE" -o StrictHostKeyChecking=no -o ConnectTimeout=10 \
    ec2-user@$PUBLIC_IP "echo 'SSH connection successful!'" || {
    echo "SSH connection failed. Waiting another 30 seconds..."
    sleep 30
}

# Copy deployment package
echo "Copying deployment package to EC2..."
scp -i "$KEY_FILE" -o StrictHostKeyChecking=no \
    deployment-package.tar.gz \
    ec2-user@$PUBLIC_IP:~/

echo "✓ Package copied"

# Extract and deploy
echo ""
echo "Running deployment on EC2 instance..."
echo "This will take 5-10 minutes (installing Docker, building images)..."
echo ""

ssh -i "$KEY_FILE" -o StrictHostKeyChecking=no ec2-user@$PUBLIC_IP << 'ENDSSH'
    # Extract package
    echo "Extracting deployment package..."
    tar -xzf deployment-package.tar.gz
    cd deployment-package
    
    # Run deployment script
    bash deploy-on-ec2.sh
    
    # Wait a bit for services to start
    echo ""
    echo "Waiting for services to start..."
    sleep 30
    
    # Check status
    echo ""
    echo "Service status:"
    sudo docker-compose ps
ENDSSH

echo ""
echo "=========================================="
echo "✓ Deployment Complete!"
echo "=========================================="
echo ""
echo "Your application is now running at:"
echo "  http://$PUBLIC_IP:8000"
echo ""
echo "Wait 1 minute for all services to fully start, then test:"
echo "  curl http://$PUBLIC_IP:8000/health"
echo ""
echo "To connect to the instance:"
echo "  ssh -i $KEY_FILE ec2-user@$PUBLIC_IP"
echo ""
