from pydantic import BaseModel
from uuid import UUID

"""
Helpers
"""


"""
/documents/presigned-urls
"""
class DocumentUploadData(BaseModel):
    document_id: str
    object_key: str
    presigned_url: str
    status: str

class GeneratePresignedUrlsResponse(BaseModel):
    documents: list[DocumentUploadData]


