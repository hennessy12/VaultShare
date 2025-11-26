"""
Client script to download and decrypt files from Cryptic microservices
"""
from umbral import (
    SecretKey,
    PublicKey,
    VerifiedCapsuleFrag,
    decrypt_reencrypted,
    Capsule,
)
import requests
import os
import sys

# API Gateway URL
API_GATEWAY = os.getenv("API_GATEWAY_URL", "http://localhost:8000")

def get_user_keys(client_id: str):
    """Get user's private keys from auth service"""
    print(f"Fetching keys for {client_id}...")
    
    # For decryption, we need private keys
    # This would typically require authentication in a real system
    # For now, we'll access the auth service directly
    auth_service = os.getenv("AUTH_SERVICE_URL", "http://localhost:8001")
    
    response = requests.get(
        f"{auth_service}/users/{client_id}/keys",
        params={"include_private": True}
    )
    
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Error: Could not get keys for {client_id}")
        print(response.json())
        sys.exit(1)


def check_access(file_name: str, owner_id: str, requester_id: str):
    """Check if requester has access to the file"""
    access_service = os.getenv("ACCESS_CONTROL_SERVICE_URL", "http://localhost:8003")
    
    response = requests.get(
        f"{access_service}/access/check",
        params={
            "file_name": file_name,
            "owner_id": owner_id,
            "requester_id": requester_id
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        if data.get("has_access"):
            return data.get("cfrags")
        else:
            return None
    else:
        print(f"Error checking access: {response.json()}")
        return None


def get_encrypted_file(file_name: str, owner_id: str):
    """Get encrypted file data"""
    file_service = os.getenv("FILE_SERVICE_URL", "http://localhost:8002")
    
    response = requests.get(
        f"{file_service}/files/{file_name}",
        params={"client_id": owner_id}
    )
    
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Error: File not found")
        print(response.json())
        sys.exit(1)


def decrypt_file(
    capsules_hex: list,
    ciphertexts_hex: list,
    cfrags_hex: list,
    requester_secret_key: bytes,
    owner_public_key: bytes
):
    """Decrypt the file using re-encrypted data"""
    print("Decrypting file...")
    
    requester_sk = SecretKey.from_bytes(requester_secret_key)
    owner_pk = PublicKey.from_bytes(owner_public_key)
    
    decrypted_lines = []
    
    for idx, (capsule_hex, ciphertext_hex, cfrag_hex) in enumerate(zip(capsules_hex, ciphertexts_hex, cfrags_hex)):
        capsule = Capsule.from_bytes(bytes.fromhex(capsule_hex))
        ciphertext = bytes.fromhex(ciphertext_hex)
        cfrag = VerifiedCapsuleFrag.from_verified_bytes(bytes.fromhex(cfrag_hex))
        
        cleartext = decrypt_reencrypted(
            receiving_sk=requester_sk,
            delegating_pk=owner_pk,
            capsule=capsule,
            verified_cfrags=[cfrag],
            ciphertext=ciphertext,
        )
        
        decrypted_lines.append(cleartext.decode())
    
    return "".join(decrypted_lines)


def main():
    print("=" * 60)
    print("Cryptic File Decrypt - Microservices Version")
    print("=" * 60)
    
    # Get user input
    file_name = input("\nEnter the file name to decrypt: ").strip()
    owner_id = input("Enter the file owner ID (default: pwnd): ").strip() or "pwnd"
    requester_id = input("Enter your client ID (default: client2): ").strip() or "client2"
    
    print(f"\nFile: {file_name}")
    print(f"Owner: {owner_id}")
    print(f"Requester: {requester_id}")
    print()
    
    # Step 1: Check if requester has access
    print("Checking access permissions...")
    cfrags_hex = check_access(file_name, owner_id, requester_id)
    
    if not cfrags_hex:
        print(f"\n❌ Access denied!")
        print(f"You don't have permission to access '{file_name}'")
        print(f"Please request access from the owner first.")
        sys.exit(1)
    
    print(f"✓ Access granted!")
    
    # Step 2: Get requester's private keys
    requester_keys = get_user_keys(requester_id)
    
    # Step 3: Get owner's public key
    auth_service = os.getenv("AUTH_SERVICE_URL", "http://localhost:8001")
    response = requests.get(
        f"{auth_service}/users/{owner_id}/keys",
        params={"include_private": False}
    )
    owner_keys = response.json()
    
    # Step 4: Get encrypted file
    file_data = get_encrypted_file(file_name, owner_id)
    
    # Step 5: Decrypt the file
    decrypted_content = decrypt_file(
        capsules_hex=file_data["capsule"],
        ciphertexts_hex=file_data["ciphertext"],
        cfrags_hex=cfrags_hex,
        requester_secret_key=requester_keys["secret_key"],
        owner_public_key=owner_keys["public_key"]
    )
    
    print(f"✓ File decrypted successfully!")
    print("\n" + "=" * 60)
    print("DECRYPTED CONTENT:")
    print("=" * 60)
    print(decrypted_content)
    print("=" * 60)
    
    # Option to save to file
    save = input("\nSave decrypted content to file? (y/n): ").strip().lower()
    if save == 'y':
        output_file = input("Enter output filename: ").strip()
        with open(output_file, 'w') as f:
            f.write(decrypted_content)
        print(f"✓ Saved to {output_file}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nDecryption cancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)