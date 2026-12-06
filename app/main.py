"""
API Gateway for Revix backend

python -m uvicorn app.main:app --reload
ngrok http 8000
"""
from fastapi import FastAPI, BackgroundTasks
from app.endpoints import auth, documents, study_sets

app = FastAPI(title="Revix Backend")

@app.get("/")
async def read_root():
    return {
        "status": "200",
        "message": "healthy!"
    }

""" Initialize Routers """
api_prefix = "/api/v1"
# app.include_router(auth.router, prefix=api_prefix)
app.include_router(documents.router, prefix=api_prefix)
app.include_router(study_sets.router, prefix=api_prefix)