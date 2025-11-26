# Cryptic Microservices - Quick Start

## Step 1: Start All Services
```bash
# Build and start all services
docker-compose up --build

# Or start in background
docker-compose up -d
```

Wait for all services to be healthy (~30 seconds).

## Step 2: Verify Services are Running
```bash
# Check health
curl http://localhost:8000/health
```

You should see all services as "healthy".

## Step 3: Upload Your First File
```bash
cd clients
pip install -r requirements.txt

# Create a test file
echo "Hello from Cryptic!" > test.txt

# Upload it
python client-upload.py
# Enter: test.txt, pwnd
```

## Step 4: Request Access (Different User)
```bash
python client-request-access.py
# Enter: test.txt, pwnd, client2
```

## Step 5: Grant Access
```bash
python client-manage-access.py
# Enter: pwnd
# Select option 1, enter request number 1
```

## Step 6: Download and Decrypt
```bash
python client-decrypt.py
# Enter: test.txt, pwnd, client2
```

You should see "Hello from Cryptic!" decrypted!

## Architecture Overview
```
┌─────────────┐
│   Clients   │
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│  API Gateway    │ :8000
└────────┬────────┘
         │
    ┌────┴────┬─────────────┬────────────────┐
    ▼         ▼             ▼                ▼
┌────────┐ ┌──────┐  ┌──────────┐    ┌──────────┐
│  Auth  │ │ File │  │  Access  │    │ MongoDB  │
│Service │ │Service│  │ Control  │    │          │
│ :8001  │ │ :8002│  │  :8003   │    │  :27017  │
└────────┘ └──────┘  └──────────┘    └──────────┘
```

## Next Steps

- Deploy to AWS/Azure (see DEPLOYMENT.md)
- Add authentication/authorization
- Implement file versioning
- Add S3/Blob storage integration