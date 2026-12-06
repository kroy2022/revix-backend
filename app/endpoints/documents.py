from fastapi import APIRouter, Request
from app.documents import service
from app.documents.schemas.requests import GeneratePresignedUrlsRequest
from app.documents.schemas.responses import GeneratePresignedUrlsResponse

router = APIRouter(prefix="/documents")

@router.post("/presigned-urls")
def generate_presigned_urls(request: GeneratePresignedUrlsRequest) -> GeneratePresignedUrlsResponse:
    
    return service.generate_presigned_urls(request.set_id, request.documents)
