from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from pymongo.collection import Collection
from typing import TypedDict
from contextlib import asynccontextmanager
from umbral import SecretKey, PublicKey, Signer, generate_kfrags, Capsule, reencrypt
import os


class ClientKeyPair(TypedDict):
    public_key: bytes
    secret_key: bytes
    signing_key: bytes
    verifying_key: bytes
    client_id: str


class ProxyKeyPair(TypedDict):
    public_key: bytes
    verifying_key: bytes
    client_id: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    mongo_uri = os.getenv("MONGO_URI", "mongodb://mongodb:27017/")
    app.state.mongoclient = MongoClient(mongo_uri)
    yield
    app.state.mongoclient.close()


app = FastAPI(title="Auth Service", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/users/register")
async def register_user(client_id: str):
    """Register a new user and generate cryptographic keys"""
    if not client_id:
        raise HTTPException(status_code=400, detail="Client ID is required")
    
    key_db = app.state.mongoclient["client-keystore"]
    key_collection: Collection[ClientKeyPair] = key_db["client_keypair"]
    proxy_db = app.state.mongoclient["proxy-keystore"]
    proxy_collection: Collection[ProxyKeyPair] = proxy_db["proxy_public_keylist"]
    
    # Check if user already exists
    existing = key_collection.find_one({"client_id": client_id})
    if existing:
        return {"message": "User already exists", "client_id": client_id}
    
    # Generate keys
    secret_key = SecretKey.random()
    public_key = secret_key.public_key()
    signing_key = SecretKey.random()
    verifying_key = signing_key.public_key()
    
    # Store in client keystore
    key_collection.insert_one({
        "public_key": bytes(public_key),
        "secret_key": secret_key.to_secret_bytes(),
        "signing_key": signing_key.to_secret_bytes(),
        "verifying_key": bytes(verifying_key),
        "client_id": client_id,
    })
    
    # Store public keys in proxy keystore
    proxy_collection.insert_one({
        "public_key": bytes(public_key),
        "verifying_key": bytes(verifying_key),
        "client_id": client_id,
    })
    
    return {
        "message": "User registered successfully",
        "client_id": client_id,
        "public_key": bytes(public_key).hex()
    }


@app.get("/users/{client_id}/keys")
async def get_user_keys(client_id: str, include_private: bool = False):
    """Get user's keys (public by default, private if requested)"""
    if not client_id:
        raise HTTPException(status_code=400, detail="Client ID is required")
    
    if include_private:
        # Return from client keystore (includes private keys)
        key_db = app.state.mongoclient["client-keystore"]
        key_collection: Collection[ClientKeyPair] = key_db["client_keypair"]
        keys = key_collection.find_one({"client_id": client_id}, {"_id": 0})
    else:
        # Return from proxy keystore (public keys only)
        proxy_db = app.state.mongoclient["proxy-keystore"]
        proxy_collection: Collection[ProxyKeyPair] = proxy_db["proxy_public_keylist"]
        keys = proxy_collection.find_one({"client_id": client_id}, {"_id": 0})
    
    if not keys:
        raise HTTPException(status_code=404, detail="User keys not found")
    
    return keys


@app.post("/keys/generate")
async def generate_keys(client_id: str):
    """Generate or retrieve keys for a user"""
    if not client_id:
        raise HTTPException(status_code=400, detail="Client ID is required")
    
    key_db = app.state.mongoclient["client-keystore"]
    key_collection: Collection[ClientKeyPair] = key_db["client_keypair"]
    proxy_db = app.state.mongoclient["proxy-keystore"]
    proxy_collection: Collection[ProxyKeyPair] = proxy_db["proxy_public_keylist"]
    
    # Check if keys already exist
    existing = key_collection.find_one({"client_id": client_id})
    if existing:
        return {
            "message": "Keys already exist",
            "public_key": existing["public_key"].hex()
        }
    
    # Generate new keys
    secret_key = SecretKey.random()
    public_key = secret_key.public_key()
    signing_key = SecretKey.random()
    verifying_key = signing_key.public_key()
    
    # Store keys
    key_collection.insert_one({
        "public_key": bytes(public_key),
        "secret_key": secret_key.to_secret_bytes(),
        "signing_key": signing_key.to_secret_bytes(),
        "verifying_key": bytes(verifying_key),
        "client_id": client_id,
    })
    
    proxy_collection.insert_one({
        "public_key": bytes(public_key),
        "verifying_key": bytes(verifying_key),
        "client_id": client_id,
    })
    
    return {
        "message": "Keys generated successfully",
        "public_key": bytes(public_key).hex()
    }


@app.post("/keys/reencryption")
async def generate_reencryption_keys(
    owner_id: str,
    requester_id: str,
    capsules: list[str]  # hex-encoded capsules
):
    """Generate re-encryption keys (kfrags) and cfrags"""
    if not owner_id or not requester_id:
        raise HTTPException(
            status_code=400,
            detail="Owner ID and requester ID are required"
        )
    
    key_db = app.state.mongoclient["client-keystore"]
    key_collection: Collection[ClientKeyPair] = key_db["client_keypair"]
    proxy_db = app.state.mongoclient["proxy-keystore"]
    proxy_collection: Collection[ProxyKeyPair] = proxy_db["proxy_public_keylist"]
    
    # Get owner's secret key
    owner_keys = key_collection.find_one({"client_id": owner_id})
    if not owner_keys:
        raise HTTPException(status_code=404, detail="Owner keys not found")
    
    # Get requester's public key
    requester_keys = proxy_collection.find_one({"client_id": requester_id})
    if not requester_keys:
        raise HTTPException(status_code=404, detail="Requester keys not found")
    
    owner_sk = SecretKey.from_bytes(owner_keys["secret_key"])
    owner_signer = Signer(owner_sk)
    requester_pk = PublicKey.from_bytes(requester_keys["public_key"])
    
    # Generate kfrags
    kfrags = generate_kfrags(
        delegating_sk=owner_sk,
        receiving_pk=requester_pk,
        signer=owner_signer,
        threshold=1,
        shares=1,
    )
    
    # Generate cfrags for each capsule
    cfrags: list[str] = []
    for capsule_hex in capsules:
        capsule_bytes = bytes.fromhex(capsule_hex)
        capsule = Capsule.from_bytes(capsule_bytes)
        cfrag = reencrypt(capsule=capsule, kfrag=kfrags[0])
        cfrags.append(cfrag.__bytes__().hex())
    
    return {
        "message": "Re-encryption keys generated successfully",
        "cfrags": cfrags
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "auth-service"}