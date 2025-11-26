#!/bin/bash

set -e

echo "=========================================="
echo "Preparing Deployment Package"
echo "=========================================="

DEPLOY_DIR="deployment-package"

# Clean and create deployment directory
rm -rf $DEPLOY_DIR
mkdir -p $DEPLOY_DIR

# Copy necessary files
echo "Copying project files..."
cp -r ../services $DEPLOY_DIR/
cp ../docker-compose.yml $DEPLOY_DIR/

# Create .env file
echo "Creating environment configuration..."
cat > $DEPLOY_DIR/.env << 'ENVEOF'
MONGO_URI=mongodb://mongodb:27017/
ENVEOF

# Create deployment script for EC2
cat > $DEPLOY_DIR/deploy-on-ec2.sh << 'INNEREOF'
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
INNEREOF

chmod +x $DEPLOY_DIR/deploy-on-ec2.sh

# Create a tar file
echo "Creating deployment package..."
tar -czf deployment-package.tar.gz $DEPLOY_DIR

echo ""
echo "✓ Deployment package created: deployment-package.tar.gz"
echo ""
ls -lh deployment-package.tar.gz
