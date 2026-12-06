from pydantic import BaseModel
from uuid import UUID


"""
/documents/presigned-urls
"""
class DocumentUploadMetadata(BaseModel):
    document_id: UUID
    filename: str
    filetype: str

class GeneratePresignedUrlsRequest(BaseModel):
    set_id: UUID
    documents: list[DocumentUploadMetadata]
    
"""
"""