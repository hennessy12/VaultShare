#!/bin/bash

set -e

echo "=========================================="
echo "Creating EC2 Instance for Cryptic"
echo "=========================================="

AWS_REGION="us-east-2"
KEY_NAME="cryptic-key"
INSTANCE_NAME="cryptic-microservices"
SECURITY_GROUP_NAME="cryptic-sg"

# Check if key already exists in AWS
echo "Checking for existing key pair in AWS..."
KEY_EXISTS=$(aws ec2 describe-key-pairs \
    --region $AWS_REGION \
    --key-names $KEY_NAME 2>/dev/null || echo "not found")

if [[ "$KEY_EXISTS" == "not found" ]]; then
    echo "Creating new SSH key pair..."
    aws ec2 create-key-pair \
        --key-name $KEY_NAME \
        --region $AWS_REGION \
        --query 'KeyMaterial' \
        --output text > $KEY_NAME.pem
    chmod 400 $KEY_NAME.pem
    echo "✓ Key pair created: $KEY_NAME.pem"
else
    echo "⚠️  Key pair '$KEY_NAME' already exists in AWS"
    if [ ! -f "$KEY_NAME.pem" ]; then
        echo "ERROR: Key exists in AWS but $KEY_NAME.pem file not found locally!"
        echo "Please either:"
        echo "1. Delete the key from AWS Console and run again, OR"
        echo "2. Download the .pem file you saved when creating the key"
        exit 1
    else
        echo "✓ Using existing key pair: $KEY_NAME.pem"
    fi
fi

# Get default VPC ID
echo "Getting default VPC..."
VPC_ID=$(aws ec2 describe-vpcs \
    --region $AWS_REGION \
    --filters "Name=isDefault,Values=true" \
    --query 'Vpcs[0].VpcId' \
    --output text)
echo "✓ Using VPC: $VPC_ID"

# Create security group
echo "Creating security group..."
SECURITY_GROUP_ID=$(aws ec2 create-security-group \
    --group-name $SECURITY_GROUP_NAME \
    --description "Security group for Cryptic microservices" \
    --vpc-id $VPC_ID \
    --region $AWS_REGION \
    --query 'GroupId' \
    --output text 2>/dev/null || \
    aws ec2 describe-security-groups \
        --group-names $SECURITY_GROUP_NAME \
        --region $AWS_REGION \
        --query 'SecurityGroups[0].GroupId' \
        --output text)

echo "✓ Security group: $SECURITY_GROUP_ID"

# Add security group rules
echo "Configuring security group rules..."
aws ec2 authorize-security-group-ingress \
    --group-id $SECURITY_GROUP_ID \
    --protocol tcp \
    --port 22 \
    --cidr 0.0.0.0/0 \
    --region $AWS_REGION 2>/dev/null || echo "  SSH rule already exists"

aws ec2 authorize-security-group-ingress \
    --group-id $SECURITY_GROUP_ID \
    --protocol tcp \
    --port 8000 \
    --cidr 0.0.0.0/0 \
    --region $AWS_REGION 2>/dev/null || echo "  Port 8000 rule already exists"

aws ec2 authorize-security-group-ingress \
    --group-id $SECURITY_GROUP_ID \
    --protocol tcp \
    --port 80 \
    --cidr 0.0.0.0/0 \
    --region $AWS_REGION 2>/dev/null || echo "  HTTP rule already exists"

echo "✓ Security group configured"

# Get latest Amazon Linux 2023 AMI
echo "Finding latest Amazon Linux 2023 AMI..."
AMI_ID=$(aws ec2 describe-images \
    --owners amazon \
    --filters "Name=name,Values=al2023-ami-2023*-x86_64" \
              "Name=state,Values=available" \
    --query 'sort_by(Images, &CreationDate)[-1].ImageId' \
    --output text \
    --region $AWS_REGION)

if [ -z "$AMI_ID" ] || [ "$AMI_ID" == "None" ]; then
    echo "Amazon Linux 2023 not found, using Amazon Linux 2..."
    AMI_ID=$(aws ec2 describe-images \
        --owners amazon \
        --filters "Name=name,Values=amzn2-ami-hvm-*-x86_64-gp2" \
        --query 'sort_by(Images, &CreationDate)[-1].ImageId' \
        --output text \
        --region $AWS_REGION)
fi

echo "✓ Using AMI: $AMI_ID"

# Use t3.micro (Free Tier eligible in your region)
INSTANCE_TYPE="t3.micro"
echo ""
echo "Using instance type: $INSTANCE_TYPE (Free Tier eligible)"
echo "1 GB RAM, 2 vCPUs (better than t2.micro!)"
echo ""

# Create EC2 instance
echo "Launching EC2 instance ($INSTANCE_TYPE)..."
INSTANCE_ID=$(aws ec2 run-instances \
    --image-id $AMI_ID \
    --instance-type $INSTANCE_TYPE \
    --key-name $KEY_NAME \
    --security-group-ids $SECURITY_GROUP_ID \
    --region $AWS_REGION \
    --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=$INSTANCE_NAME}]" \
    --query 'Instances[0].InstanceId' \
    --output text)

echo "✓ Instance ID: $INSTANCE_ID"
echo ""
echo "Waiting for instance to be running (this takes ~30 seconds)..."
aws ec2 wait instance-running --instance-ids $INSTANCE_ID --region $AWS_REGION

# Get public IP
PUBLIC_IP=$(aws ec2 describe-instances \
    --instance-ids $INSTANCE_ID \
    --region $AWS_REGION \
    --query 'Reservations[0].Instances[0].PublicIpAddress' \
    --output text)

echo ""
echo "=========================================="
echo "✓ EC2 Instance Created Successfully!"
echo "=========================================="
echo "Instance ID: $INSTANCE_ID"
echo "Public IP: $PUBLIC_IP"
echo "Instance Type: $INSTANCE_TYPE (Free Tier)"
echo "SSH Key: $KEY_NAME.pem"
echo ""
echo "💡 Remember to STOP the instance when not in use!"
echo "   Use: ../manage.sh (option 6)"
echo ""
echo "To connect:"
echo "  ssh -i $KEY_NAME.pem ec2-user@$PUBLIC_IP"
echo ""
echo "Saving connection info..."
cat > connection-info.txt << INNEREOF
EC2 Instance Information
========================
Instance ID: $INSTANCE_ID
Public IP: $PUBLIC_IP
Region: $AWS_REGION
Instance Type: $INSTANCE_TYPE
SSH Command: ssh -i $KEY_NAME.pem ec2-user@$PUBLIC_IP
API Gateway URL: http://$PUBLIC_IP:8000
========================
INNEREOF

echo "✓ Connection info saved to connection-info.txt"
