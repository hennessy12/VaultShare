#!/bin/bash

# Read public IP
PUBLIC_IP=$(grep "Public IP:" connection-info.txt | awk '{print $3}')
API_URL="http://$PUBLIC_IP:8000"

echo "=========================================="
echo "Testing Cryptic Deployment"
echo "=========================================="
echo "API Gateway URL: $API_URL"
echo ""

echo "Waiting 30 seconds for services to be fully ready..."
sleep 30

# Test health endpoint
echo ""
echo "1. Testing health endpoint..."
curl -s $API_URL/health | python3 -m json.tool || echo "Service might still be starting..."
echo ""

sleep 10

# Register a user
echo "2. Registering test user..."
curl -s -X POST "$API_URL/users/register?client_id=testuser" | python3 -m json.tool
echo ""

# List files (should be empty)
echo "3. Listing files for testuser..."
curl -s "$API_URL/filelist?client_id=testuser" | python3 -m json.tool
echo ""

echo "=========================================="
echo "✓ Basic tests complete!"
echo "=========================================="
echo ""
echo "Your API is accessible at: $API_URL"
echo ""
echo "Next steps:"
echo "1. Test from your computer:"
echo "   cd ../clients"
echo "   export API_GATEWAY_URL=$API_URL"
echo "   python client-upload.py"
echo ""
