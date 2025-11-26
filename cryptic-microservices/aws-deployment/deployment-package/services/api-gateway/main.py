from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import httpx
import os

app = FastAPI(title="API Gateway")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Service URLs
AUTH_SERVICE = os.getenv("AUTH_SERVICE_URL", "http://auth-service:8001")
FILE_SERVICE = os.getenv("FILE_SERVICE_URL", "http://file-service:8002")
ACCESS_SERVICE = os.getenv("ACCESS_CONTROL_SERVICE_URL", "http://access-control-service:8003")


@app.get("/")
async def root():
    return {
        "message": "Cryptic API Gateway",
        "services": {
            "auth": AUTH_SERVICE,
            "file": FILE_SERVICE,
            "access": ACCESS_SERVICE
        }
    }


# ===== Auth Service Routes =====
@app.post("/users/register")
async def register_user(client_id: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{AUTH_SERVICE}/users/register",
            params={"client_id": client_id}
        )
        return JSONResponse(content=response.json(), status_code=response.status_code)


# ===== File Service Routes =====
@app.get("/filelist")
async def get_file_list(client_id: str):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{FILE_SERVICE}/files",
            params={"client_id": client_id}
        )
        return JSONResponse(content=response.json(), status_code=response.status_code)


@app.post("/files/upload")
async def upload_file(request: Request):
    data = await request.json()
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{FILE_SERVICE}/files/upload",
            json=data
        )
        return JSONResponse(content=response.json(), status_code=response.status_code)


@app.delete("/deletefile")
async def delete_file(file_name: str, client_id: str):
    async with httpx.AsyncClient() as client:
        response = await client.delete(
            f"{FILE_SERVICE}/files/{file_name}",
            params={"client_id": client_id}
        )
        return JSONResponse(content=response.json(), status_code=response.status_code)


# ===== Access Control Routes =====
@app.post("/accessrequest")
async def access_request(file_name: str, client_id: str, requester_id: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{ACCESS_SERVICE}/access/request",
            params={
                "file_name": file_name,
                "client_id": client_id,
                "requester_id": requester_id
            }
        )
        return JSONResponse(content=response.json(), status_code=response.status_code)


@app.get("/allrequests")
async def get_all_requests(client_id: str):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{ACCESS_SERVICE}/access/requests",
            params={"client_id": client_id}
        )
        return JSONResponse(content=response.json(), status_code=response.status_code)


@app.post("/accesscontrol")
async def grant_access(file_name: str, owner_id: str, requester_id: str, grant: bool):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{ACCESS_SERVICE}/access/grant",
            params={
                "file_name": file_name,
                "owner_id": owner_id,
                "requester_id": requester_id,
                "grant": grant
            }
        )
        return JSONResponse(content=response.json(), status_code=response.status_code)


@app.get("/revokeaccess")
async def revoke_access(file_name: str, owner_id: str, requester_id: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{ACCESS_SERVICE}/access/revoke",
            params={
                "file_name": file_name,
                "owner_id": owner_id,
                "requester_id": requester_id
            }
        )
        return JSONResponse(content=response.json(), status_code=response.status_code)


@app.get("/health")
async def health_check():
    """Check health of all services"""
    health_status = {}
    
    services = {
        "auth": AUTH_SERVICE,
        "file": FILE_SERVICE,
        "access": ACCESS_SERVICE
    }
    
    async with httpx.AsyncClient() as client:
        for service_name, service_url in services.items():
            try:
                response = await client.get(f"{service_url}/health", timeout=5.0)
                health_status[service_name] = response.json()
            except Exception as e:
                health_status[service_name] = {"status": "unhealthy", "error": str(e)}
    
    return {"gateway": "healthy", "services": health_status}