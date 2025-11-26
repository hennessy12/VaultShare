"""
Client script to request access to files
"""
import requests
import os
import sys

API_GATEWAY = os.getenv("API_GATEWAY_URL", "http://localhost:8000")

def list_my_requests(client_id: str):
    """List all access requests made by this user"""
    # This would need a new endpoint to list requests by requester
    # For now, just show pending requests
    print(f"\nYour pending access requests:")
    print("-" * 60)
    # Implementation would go here
    

def request_access(file_name: str, owner_id: str, requester_id: str):
    """Request access to a file"""
    print(f"\nRequesting access to '{file_name}' owned by '{owner_id}'...")
    
    response = requests.post(
        f"{API_GATEWAY}/accessrequest",
        params={
            "file_name": file_name,
            "client_id": owner_id,
            "requester_id": requester_id
        }
    )
    
    if response.status_code == 200:
        print("✓ Access request submitted successfully!")
        print("The file owner will be notified and can grant you access.")
        return True
    else:
        print(f"❌ Error: {response.json()}")
        return False


def main():
    print("=" * 60)
    print("Cryptic Access Request")
    print("=" * 60)
    
    file_name = input("\nEnter the file name: ").strip()
    owner_id = input("Enter the file owner ID: ").strip()
    requester_id = input("Enter your client ID (default: client2): ").strip() or "client2"
    
    request_access(file_name, owner_id, requester_id)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nCancelled by user")
        sys.exit(0)