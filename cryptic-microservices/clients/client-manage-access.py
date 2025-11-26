"""
Client script to manage access requests (for file owners)
"""
import requests
import os
import sys

API_GATEWAY = os.getenv("API_GATEWAY_URL", "http://localhost:8000")

def list_pending_requests(owner_id: str):
    """List all pending access requests for owner's files"""
    print(f"\nFetching pending requests for {owner_id}...")
    
    response = requests.get(
        f"{API_GATEWAY}/allrequests",
        params={"client_id": owner_id}
    )
    
    if response.status_code == 200:
        data = response.json()
        requests_list = data.get("requests", [])
        
        if not requests_list:
            print("No pending access requests.")
            return []
        
        print("\n" + "=" * 60)
        print("PENDING ACCESS REQUESTS")
        print("=" * 60)
        
        for idx, req in enumerate(requests_list, 1):
            status = "✓ GRANTED" if req.get("status") else "⏳ PENDING"
            print(f"\n{idx}. File: {req['file_name']}")
            print(f"   Requester: {req['recipient_id']}")
            print(f"   Status: {status}")
        
        print("=" * 60)
        return requests_list
    else:
        print(f"Error: {response.json()}")
        return []


def grant_access(file_name: str, owner_id: str, requester_id: str):
    """Grant access to a requester"""
    print(f"\nGranting access to {requester_id} for '{file_name}'...")
    
    response = requests.post(
        f"{API_GATEWAY}/accesscontrol",
        params={
            "file_name": file_name,
            "owner_id": owner_id,
            "requester_id": requester_id,
            "grant": True
        }
    )
    
    if response.status_code == 200:
        print("✓ Access granted successfully!")
        return True
    else:
        print(f"❌ Error: {response.json()}")
        return False


def deny_access(file_name: str, owner_id: str, requester_id: str):
    """Deny access to a requester"""
    print(f"\nDenying access to {requester_id} for '{file_name}'...")
    
    response = requests.post(
        f"{API_GATEWAY}/accesscontrol",
        params={
            "file_name": file_name,
            "owner_id": owner_id,
            "requester_id": requester_id,
            "grant": False
        }
    )
    
    if response.status_code == 200:
        print("✓ Access denied")
        return True
    else:
        print(f"❌ Error: {response.json()}")
        return False


def revoke_access(file_name: str, owner_id: str, requester_id: str):
    """Revoke previously granted access"""
    print(f"\nRevoking access from {requester_id} for '{file_name}'...")
    
    response = requests.get(
        f"{API_GATEWAY}/revokeaccess",
        params={
            "file_name": file_name,
            "owner_id": owner_id,
            "requester_id": requester_id
        }
    )
    
    if response.status_code == 200:
        print("✓ Access revoked successfully!")
        return True
    else:
        print(f"❌ Error: {response.json()}")
        return False


def main():
    print("=" * 60)
    print("Cryptic Access Management")
    print("=" * 60)
    
    owner_id = input("\nEnter your client ID (default: pwnd): ").strip() or "pwnd"
    
    while True:
        requests_list = list_pending_requests(owner_id)
        
        if not requests_list:
            print("\nNo requests to manage.")
            break
        
        print("\nOptions:")
        print("1. Grant access")
        print("2. Deny access")
        print("3. Revoke access")
        print("4. Refresh list")
        print("5. Exit")
        
        choice = input("\nEnter your choice (1-5): ").strip()
        
        if choice == "5":
            break
        elif choice == "4":
            continue
        elif choice in ["1", "2", "3"]:
            try:
                req_num = int(input("Enter request number: ")) - 1
                if 0 <= req_num < len(requests_list):
                    req = requests_list[req_num]
                    file_name = req["file_name"]
                    requester_id = req["recipient_id"]
                    
                    if choice == "1":
                        grant_access(file_name, owner_id, requester_id)
                    elif choice == "2":
                        deny_access(file_name, owner_id, requester_id)
                    elif choice == "3":
                        revoke_access(file_name, owner_id, requester_id)
                else:
                    print("Invalid request number")
            except ValueError:
                print("Invalid input")
        else:
            print("Invalid choice")
        
        input("\nPress Enter to continue...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nExiting...")
        sys.exit(0)