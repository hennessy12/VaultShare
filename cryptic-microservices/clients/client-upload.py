"""
Client script to encrypt and upload files to Cryptic microservices
"""
from umbral import SecretKey, PublicKey, Signer, encrypt
from time import gmtime
import requests
import os
import sys

# API Gateway URL
API_GATEWAY = os.getenv("API_GATEWAY_URL", "http://localhost:8000")

def get_or_create_keys(client_id: str):
    """Get existing keys or create new ones via auth service"""
    print(f"Checking keys for {client_id}...")
    
    # First try to register (creates if doesn't exist)
    response = requests.post(
        f"{API_GATEWAY}/users/register",
        params={"client_id": client_id}
    )
    
    if response.status_code == 200:
        data = response.json()
        # If public_key is in response, return it
        if "public_key" in data:
            print(f"Keys ready for {client_id}")
            return data
        
        # If not, fetch keys separately (user already existed)
        print(f"User exists, fetching keys...")
        # For now, we need to call auth service directly
        auth_service_url = os.getenv("AUTH_SERVICE_URL", "http://localhost:8001")
        
        # Try via gateway first
        try:
            keys_response = requests.get(
                f"{auth_service_url}/users/{client_id}/keys",
                params={"include_private": False}
            )
            if keys_response.status_code == 200:
                keys_data = keys_response.json()
                # Convert bytes to hex if needed
                if isinstance(keys_data.get("public_key"), list):
                    keys_data["public_key"] = bytes(keys_data["public_key"]).hex()
                print(f"Keys ready for {client_id}")
                return keys_data
        except:
            pass
        
        # If that didn't work, try to re-register by deleting first
        print(f"Please use a different client_id or contact admin to reset {client_id}")
        sys.exit(1)
    else:
        print(f"Error getting keys: {response.json()}")
        sys.exit(1)


def encrypt_file(file_path: str, public_key_hex: str):
    """Encrypt a file line by line"""
    public_key = PublicKey.from_bytes(bytes.fromhex(public_key_hex))
    
    capsules = []
    ciphertexts = []
    
    try:
        with open(file_path, 'r') as f:
            for line in f:
                capsule, ciphertext = encrypt(public_key, line.encode())
                capsules.append(capsule.__bytes__().hex())
                ciphertexts.append(ciphertext.hex())
        
        file_size = os.path.getsize(file_path)
        return capsules, ciphertexts, file_size
    
    except FileNotFoundError:
        print(f"Error: File '{file_path}' not found")
        sys.exit(1)
    except Exception as e:
        print(f"Error encrypting file: {e}")
        sys.exit(1)


def upload_encrypted_file(file_name: str, client_id: str, capsules: list, ciphertexts: list, size: int):
    """Upload encrypted file via API gateway"""
    print(f"Uploading {file_name}...")
    
    response = requests.post(
        f"{API_GATEWAY}/files/upload",
        json={
            "file_name": file_name,
            "client_id": client_id,
            "capsules": capsules,
            "ciphertexts": ciphertexts,
            "size": size
        }
    )
    
    if response.status_code == 200:
        print(f"✓ {file_name} uploaded successfully!")
        return response.json()
    else:
        print(f"Error uploading file: {response.json()}")
        sys.exit(1)


def main():
    print("=" * 60)
    print("Cryptic File Upload - Microservices Version")
    print("=" * 60)
    
    # Get user input
    file_path = input("\nEnter the file path to encrypt and upload: ").strip()
    client_id = input("Enter your client ID (default: pwnd): ").strip() or "pwnd"
    
    # Extract filename from path
    file_name = os.path.basename(file_path)
    
    print(f"\nFile: {file_name}")
    print(f"Owner: {client_id}")
    print()
    
    # Step 1: Ensure user has keys
    keys_response = get_or_create_keys(client_id)
    
    # Get public key
    public_key_hex = keys_response.get("public_key")
    
    # Handle if public_key is a list of bytes
    if isinstance(public_key_hex, list):
        public_key_hex = bytes(public_key_hex).hex()
    
    if not public_key_hex:
        print("Error: Could not get public key")
        print("Response:", keys_response)
        sys.exit(1)
    
    # Step 2: Encrypt the file
    print("Encrypting file...")
    capsules, ciphertexts, file_size = encrypt_file(file_path, public_key_hex)
    print(f"✓ Encrypted {len(capsules)} lines")
    
    # Step 3: Upload to server
    upload_encrypted_file(file_name, client_id, capsules, ciphertexts, file_size)
    
    print("\n" + "=" * 60)
    print("Upload complete!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nUpload cancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
