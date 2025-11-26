# Cryptic Client Scripts

Command-line tools for interacting with the Cryptic microservices.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set API Gateway URL (optional):
```bash
export API_GATEWAY_URL=http://localhost:8000
```

## Available Scripts

### 1. Upload a File
Encrypt and upload a file:
```bash
python client-upload.py
```

Example:
```
Enter the file path to encrypt and upload: test.txt
Enter your client ID (default: pwnd): pwnd
```

### 2. Request Access to a File
Request permission to access someone's file:
```bash
python client-request-access.py
```

Example:
```
Enter the file name: test.txt
Enter the file owner ID: pwnd
Enter your client ID (default: client2): client2
```

### 3. Manage Access Requests (File Owners)
View and approve/deny access requests:
```bash
python client-manage-access.py
```

### 4. Download and Decrypt a File
Download a file you have access to:
```bash
python client-decrypt.py
```

Example:
```
Enter the file name to decrypt: test.txt
Enter the file owner ID (default: pwnd): pwnd
Enter your client ID (default: client2): client2
```

### 5. List Your Files
View all your uploaded files:
```bash
python client-list-files.py
```

## Workflow Example

**Scenario:** Alice (pwnd) wants to share a file with Bob (client2)

1. **Alice uploads a file:**
```bash
python client-upload.py
# Enter: test.txt, pwnd
```

2. **Bob requests access:**
```bash
python client-request-access.py
# Enter: test.txt, pwnd, client2
```

3. **Alice grants access:**
```bash
python client-manage-access.py
# Enter: pwnd
# Select option 1 (Grant access)
# Enter request number
```

4. **Bob downloads and decrypts:**
```bash
python client-decrypt.py
# Enter: test.txt, pwnd, client2
```

## Environment Variables

- `API_GATEWAY_URL`: API Gateway endpoint (default: http://localhost:8000)
- `AUTH_SERVICE_URL`: Auth service endpoint (default: http://localhost:8001)
- `FILE_SERVICE_URL`: File service endpoint (default: http://localhost:8002)
- `ACCESS_CONTROL_SERVICE_URL`: Access control endpoint (default: http://localhost:8003)

## Troubleshooting

**Error: Connection refused**
- Make sure all services are running: `docker-compose up`

**Error: Keys not found**
- Register user first: The upload script will automatically register you

**Error: Access denied**
- Make sure the file owner has granted you access