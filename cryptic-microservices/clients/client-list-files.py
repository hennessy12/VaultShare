"""
Client script to list your files
"""
import requests
import os
import sys

API_GATEWAY = os.getenv("API_GATEWAY_URL", "http://localhost:8000")

def list_files(client_id: str):
    """List all files owned by the client"""
    print(f"\nFetching files for {client_id}...")
    
    response = requests.get(
        f"{API_GATEWAY}/filelist",
        params={"client_id": client_id}
    )
    
    if response.status_code == 200:
        data = response.json()
        files = data.get("files", [])
        
        if not files:
            print("\nNo files found.")
            return []
        
        print("\n" + "=" * 60)
        print("YOUR FILES")
        print("=" * 60)
        
        for idx, file_info in enumerate(files, 1):
            print(f"\n{idx}. {file_info['file_name']}")
            print(f"   Size: {file_info.get('size', 'Unknown')} bytes")
            print(f"   Last Modified: {file_info.get('last_modified_str', 'Unknown')}")
        
        print("=" * 60)
        return files
    else:
        print(f"Error: {response.json()}")
        return []


def delete_file(file_name: str, client_id: str):
    """Delete a file"""
    confirm = input(f"\nAre you sure you want to delete '{file_name}'? (yes/no): ").strip().lower()
    
    if confirm != "yes":
        print("Deletion cancelled.")
        return False
    
    print(f"Deleting {file_name}...")
    
    response = requests.delete(
        f"{API_GATEWAY}/deletefile",
        params={
            "file_name": file_name,
            "client_id": client_id
        }
    )
    
    if response.status_code == 200:
        print("✓ File deleted successfully!")
        return True
    else:
        print(f"❌ Error: {response.json()}")
        return False


def main():
    print("=" * 60)
    print("Cryptic File Manager")
    print("=" * 60)
    
    client_id = input("\nEnter your client ID (default: pwnd): ").strip() or "pwnd"
    
    while True:
        files = list_files(client_id)
        
        if not files:
            print("\nNo files to manage.")
            break
        
        print("\nOptions:")
        print("1. Delete a file")
        print("2. Refresh list")
        print("3. Exit")
        
        choice = input("\nEnter your choice (1-3): ").strip()
        
        if choice == "3":
            break
        elif choice == "2":
            continue
        elif choice == "1":
            try:
                file_num = int(input("Enter file number to delete: ")) - 1
                if 0 <= file_num < len(files):
                    file_name = files[file_num]["file_name"]
                    delete_file(file_name, client_id)
                else:
                    print("Invalid file number")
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