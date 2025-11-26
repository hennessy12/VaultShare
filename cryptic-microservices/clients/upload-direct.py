from umbral import SecretKey, PublicKey, encrypt
import requests
import os
import sys

API_GATEWAY = os.getenv("API_GATEWAY_URL", "http://localhost:8000")
FILE_SERVICE = os.getenv("FILE_SERVICE_URL", "http://localhost:8002")

file_path = input("Enter file path: ").strip()
client_id = input("Enter client ID (default: alice): ").strip() or "alice"

# Register user
print(f"Registering {client_id}...")
reg_resp = requests.post(f"{API_GATEWAY}/users/register?client_id={client_id}")
print(reg_resp.json())

# Get public key
if "public_key" in reg_resp.json():
    pub_key_hex = reg_resp.json()["public_key"]
else:
    print("Getting existing keys...")
    keys_resp = requests.get(f"http://18.191.166.248:8001/users/{client_id}/keys")
    if isinstance(keys_resp.json()["public_key"], list):
        pub_key_hex = bytes(keys_resp.json()["public_key"]).hex()
    else:
        pub_key_hex = keys_resp.json()["public_key"]

# Encrypt
public_key = PublicKey.from_bytes(bytes.fromhex(pub_key_hex))
capsules = []
ciphertexts = []

with open(file_path, 'r') as f:
    for line in f:
        capsule, ciphertext = encrypt(public_key, line.encode())
        capsules.append(capsule.__bytes__().hex())
        ciphertexts.append(ciphertext.hex())

file_size = os.path.getsize(file_path)
file_name = os.path.basename(file_path)

# Upload directly to file service
print(f"Uploading {file_name}...")
upload_resp = requests.post(
    f"{FILE_SERVICE}/files/upload",
    json={
        "file_name": file_name,
        "client_id": client_id,
        "capsules": capsules,
        "ciphertexts": ciphertexts,
        "size": file_size
    }
)

if upload_resp.status_code == 200:
    print(f"✓ {file_name} uploaded successfully!")
else:
    print(f"Error: {upload_resp.json()}")
