from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from pymongo.collection import Collection
from typing import TypedDict
from contextlib import asynccontextmanager
from time import gmtime
import os
import httpx


class EncryptedFile(TypedDict):
    file_name: str
    capsule: list[bytes]
    ciphertext: list[bytes]
    client_id: str
    size: int
    last_modified: list[int]


@asynccontextmanager
async def lifespan(app: FastAPI):
    mongo_uri = os.getenv("MONGO_URI", "mongodb://mongodb:27017/")
    app.state.mongoclient = MongoClient(mongo_uri)
    yield
    app.state.mongoclient.close()


app = FastAPI(title="File Service", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/files")
async def list_files(client_id: str):
    """List all files owned by a client"""
    if not client_id:
        raise HTTPException(status_code=400, detail="Client ID is required")
    
    file_db = app.state.mongoclient["cryptic"]
    file_collection: Collection[EncryptedFile] = file_db["encrypted_files"]
    
    file_list = list(
        file_collection.find(
            {"client_id": client_id},
            {"_id": 0, "file_name": 1, "size": 1, "last_modified": 1}
        )
    )
    
    # Format the response
    processed_files = []
    for f in file_list:
        processed = dict(f)
        if "last_modified" in processed and isinstance(processed["last_modified"], list) and len(processed["last_modified"]) >= 6:
            d = processed["last_modified"]
            processed["last_modified_str"] = f"{d[0]:04d}-{d[1]:02d}-{d[2]:02d} {d[3]:02d}:{d[4]:02d}:{d[5]:02d} UTC"
        else:
            processed["last_modified_str"] = "Unknown"
        if "size" not in processed:
            processed["size"] = None
        processed_files.append(processed)
    
    return {"files": processed_files}


@app.get("/files/{file_name}")
async def get_file(file_name: str, client_id: str):
    """Get encrypted file data"""
    if not file_name or not client_id:
        raise HTTPException(
            status_code=400,
            detail="File name and client ID are required"
        )
    
    file_db = app.state.mongoclient["cryptic"]
    file_collection: Collection[EncryptedFile] = file_db["encrypted_files"]
    
    enc_file = file_collection.find_one(
        {"file_name": file_name, "client_id": client_id},
        {"_id": 0}
    )
    
    if not enc_file:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Convert bytes to hex for JSON serialization
    response = dict(enc_file)
    response["capsule"] = [c.hex() for c in enc_file["capsule"]]
    response["ciphertext"] = [c.hex() for c in enc_file["ciphertext"]]
    
    return response


@app.post("/files/upload")
async def upload_file(
    file_name: str,
    client_id: str,
    capsules: list[str],  # hex-encoded
    ciphertexts: list[str],  # hex-encoded
    size: int
):
    """Upload an encrypted file"""
    if not file_name or not client_id:
        raise HTTPException(
            status_code=400,
            detail="File name and client ID are required"
        )
    
    file_db = app.state.mongoclient["cryptic"]
    file_collection: Collection[EncryptedFile] = file_db["encrypted_files"]
    
    # Convert hex back to bytes
    capsule_bytes = [bytes.fromhex(c) for c in capsules]
    ciphertext_bytes = [bytes.fromhex(c) for c in ciphertexts]
    
    file_collection.update_one(
        filter={"file_name": file_name, "client_id": client_id},
        update={
            "$set": {
                "file_name": file_name,
                "capsule": capsule_bytes,
                "ciphertext": ciphertext_bytes,
                "client_id": client_id,
                "size": size,
                "last_modified": list(gmtime()),
            }
        },
        upsert=True,
    )
    
    return {"message": f"File {file_name} uploaded successfully"}


@app.delete("/files/{file_name}")
async def delete_file(file_name: str, client_id: str):
    """Delete a file and notify access control service"""
    if not file_name or not client_id:
        raise HTTPException(
            status_code=400,
            detail="File name and client ID are required"
        )
    
    file_db = app.state.mongoclient["cryptic"]
    file_collection: Collection[EncryptedFile] = file_db["encrypted_files"]
    
    result = file_collection.delete_one(
        {"file_name": file_name, "client_id": client_id}
    )
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Notify access control service to clean up access records
    access_service_url = os.getenv(
        "ACCESS_CONTROL_SERVICE_URL",
        "http://access-control-service:8003"
    )
    try:
        async with httpx.AsyncClient() as client:
            await client.delete(
                f"{access_service_url}/access/cleanup",
                params={"file_name": file_name, "client_id": client_id}
            )
    except Exception as e:
        print(f"Warning: Could not notify access control service: {e}")
    
    return {"message": "File deleted successfully"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "file-service"}