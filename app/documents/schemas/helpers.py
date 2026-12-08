from pydantic import BaseModel
from app.global_schemas.creation_states import DocumentStatus

class DocumentChunk(BaseModel):
    id: str
    document_id: str
    page_number: int
    section_header: str
    content: str

class Document(BaseModel):
    id: str
    set_id: str
    filename: str
    filetype: str
    object_key: str
    status: DocumentStatus
    url: str | None = None