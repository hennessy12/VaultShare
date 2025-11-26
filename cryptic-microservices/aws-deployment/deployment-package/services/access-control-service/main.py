from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from pymongo.collection import Collection
from typing import TypedDict
from contextlib import asynccontextmanager
import os
import httpx


class AccessRequest(TypedDict):
    file_name: str
    client_id: str
    recipient_id: str
    status: bool


class GrantedFile(TypedDict):
    file_name: str
    client_id: str
    requester_id: str
    cfrags: list[bytes]


@asynccontextmanager
async def lifespan(app: FastAPI):
    mongo_uri = os.getenv("MONGO_URI", "mongodb://mongodb:27017/")
    app.state.mongoclient = MongoClient(mongo_uri)
    yield
    app.state.mongoclient.close()


app = FastAPI(title="Access Control Service", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/access/request")
async def request_access(file_name: str, client_id: str, requester_id: str):
    """Request access to a file"""
    if not file_name or not client_id or not requester_id:
        raise HTTPException(
            status_code=400,
            detail="File name, client ID, and requester ID are required"
        )
    
    proxy_db = app.state.mongoclient["proxy-keystore"]
    access_collection: Collection[AccessRequest] = proxy_db["access_requests"]
    
    # Check if request already exists
    existing = access_collection.find_one({
        "file_name": file_name,
        "client_id": client_id,
        "recipient_id": requester_id
    })
    
    if existing:
        return {"message": "Access request already exists"}
    
    # Ensure requester has keys (call auth service)
    auth_service_url = os.getenv("AUTH_SERVICE_URL", "http://auth-service:8001")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{auth_service_url}/keys/generate",
                params={"client_id": requester_id}
            )
            response.raise_for_status()
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate keys for requester: {str(e)}"
        )
    
    # Create access request
    access_collection.insert_one({
        "file_name": file_name,
        "client_id": client_id,
        "recipient_id": requester_id,
        "status": False,
    })
    
    return {"message": "Access request submitted successfully"}


@app.get("/access/requests")
async def get_requests(client_id: str):
    """Get all access requests for files owned by client_id"""
    if not client_id:
        raise HTTPException(status_code=400, detail="Client ID is required")
    
    proxy_db = app.state.mongoclient["proxy-keystore"]
    access_collection: Collection[AccessRequest] = proxy_db["access_requests"]
    
    requests = list(access_collection.find({"client_id": client_id}, {"_id": 0}))
    
    return {"requests": requests}


@app.post("/access/grant")
async def grant_access(
    file_name: str,
    owner_id: str,
    requester_id: str,
    grant: bool
):
    """Grant or deny access to a file"""
    if not file_name or not owner_id or not requester_id:
        raise HTTPException(
            status_code=400,
            detail="File name, owner ID, and requester ID are required"
        )
    
    proxy_db = app.state.mongoclient["proxy-keystore"]
    access_collection: Collection[AccessRequest] = proxy_db["access_requests"]
    file_db = app.state.mongoclient["cryptic"]
    granted_collection: Collection[GrantedFile] = file_db["granted_files"]
    
    # If denying, just delete the request
    if not grant:
        access_collection.delete_one({
            "file_name": file_name,
            "client_id": owner_id,
            "recipient_id": requester_id,
        })
        return {"message": "Access denied"}
    
    # Check if request exists
    access_request = access_collection.find_one({
        "file_name": file_name,
        "client_id": owner_id,
        "recipient_id": requester_id
    })
    
    if not access_request:
        raise HTTPException(status_code=404, detail="Access request not found")
    
    # Check if already granted
    existing_grant = granted_collection.find_one({
        "file_name": file_name,
        "client_id": owner_id,
        "requester_id": requester_id
    })
    
    if existing_grant:
        return {"message": "Access already granted"}
    
    # Get file capsules from file service
    file_service_url = os.getenv("FILE_SERVICE_URL", "http://file-service:8002")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{file_service_url}/files/{file_name}",
                params={"client_id": owner_id}
            )
            response.raise_for_status()
            file_data = response.json()
            capsules = file_data["capsule"]  # hex-encoded
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get file data: {str(e)}"
        )
    
    # Generate re-encryption keys via auth service
    auth_service_url = os.getenv("AUTH_SERVICE_URL", "http://auth-service:8001")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{auth_service_url}/keys/reencryption",
                json={
                    "owner_id": owner_id,
                    "requester_id": requester_id,
                    "capsules": capsules
                }
            )
            response.raise_for_status()
            reenc_data = response.json()
            cfrags_hex = reenc_data["cfrags"]
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate re-encryption keys: {str(e)}"
        )
    
    # Store granted access with cfrags
    cfrags_bytes = [bytes.fromhex(c) for c in cfrags_hex]
    granted_collection.insert_one({
        "file_name": file_name,
        "client_id": owner_id,
        "requester_id": requester_id,
        "cfrags": cfrags_bytes,
    })
    
    # Update request status
    access_collection.update_one(
        {
            "file_name": file_name,
            "client_id": owner_id,
            "recipient_id": requester_id
        },
        {"$set": {"status": True}}
    )
    
    return {"message": "Access granted successfully"}


@app.post("/access/revoke")
async def revoke_access(file_name: str, owner_id: str, requester_id: str):
    """Revoke access to a file"""
    if not file_name or not owner_id or not requester_id:
        raise HTTPException(
            status_code=400,
            detail="File name, owner ID, and requester ID are required"
        )
    
    file_db = app.state.mongoclient["cryptic"]
    granted_collection: Collection[GrantedFile] = file_db["granted_files"]
    proxy_db = app.state.mongoclient["proxy-keystore"]
    access_collection: Collection[AccessRequest] = proxy_db["access_requests"]
    
    granted_collection.delete_one({
        "file_name": file_name,
        "client_id": owner_id,
        "requester_id": requester_id
    })
    
    access_collection.delete_one({
        "file_name": file_name,
        "client_id": owner_id,
        "recipient_id": requester_id
    })
    
    return {"message": "Access revoked successfully"}


@app.get("/access/check")
async def check_access(file_name: str, owner_id: str, requester_id: str):
    """Check if a user has access to a file"""
    if not file_name or not owner_id or not requester_id:
        raise HTTPException(
            status_code=400,
            detail="File name, owner ID, and requester ID are required"
        )
    
    file_db = app.state.mongoclient["cryptic"]
    granted_collection: Collection[GrantedFile] = file_db["granted_files"]
    
    granted = granted_collection.find_one({
        "file_name": file_name,
        "client_id": owner_id,
        "requester_id": requester_id
    })
    
    has_access = granted is not None
    
    response = {"has_access": has_access}
    if has_access:
        # Return cfrags as hex
        response["cfrags"] = [c.hex() for c in granted["cfrags"]]
    
    return response


@app.delete("/access/cleanup")
async def cleanup_access(file_name: str, client_id: str):
    """Clean up all access records for a deleted file"""
    if not file_name or not client_id:
        raise HTTPException(
            status_code=400,
            detail="File name and client ID are required"
        )
    
    file_db = app.state.mongoclient["cryptic"]
    granted_collection: Collection[GrantedFile] = file_db["granted_files"]
    proxy_db = app.state.mongoclient["proxy-keystore"]
    access_collection: Collection[AccessRequest] = proxy_db["access_requests"]
    
    granted_collection.delete_many({
        "file_name": file_name,
        "client_id": client_id
    })
    
    access_collection.delete_many({
        "file_name": file_name,
        "client_id": client_id
    })
    
    return {"message": "Access records cleaned up"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "access-control-service"}