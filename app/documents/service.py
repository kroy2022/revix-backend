from app.documents.schemas.requests import DocumentUploadMetadata
from app.documents.schemas.responses import GeneratePresignedUrlsResponse, DocumentUploadData
from app.documents.schemas.helpers import DocumentChunk
from app.study_sets.service import update_study_set_status
from app.global_schemas.creation_states import DocumentStatus 
from app.clients import get_s3_client, get_supabase_client

from uuid import UUID
import uuid, os

BUCKET_NAME = os.getenv("CLOUDFLARE_BUCKET_NAME")
EXPIRATION_TIME = 3600 # URL expires in 1 hour

MIME_MAP = {
    "pdf": "application/pdf",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

supabase = get_supabase_client()
s3 = get_s3_client() 

def update_document_status(documents: list[dict], status: DocumentStatus):
    payload = []
    for document in documents:
        payload.append({
            "id": document["id"],
            "status": status,
        })

    supabase.table("documents").upsert(payload, on_conflict="id").execute()

def update_document_chunks_in_db(document_chunks: list[DocumentChunk]):
    chunks = []
    for chunk in document_chunks:
        chunks.append({
            "id": chunk.id,
            "document_id": chunk.document_id,
            "page_number": chunk.page_number,
            "section_header": chunk.section_header,
            "content": chunk.content,
        })

    supabase.table("document_chunks").upsert(chunks, on_conflict="id").execute()


def update_documents_in_db(documents: list):
    supabase.table("documents").upsert(documents, on_conflict="id").execute()


def get_document_chunks_for_documents(document_ids: list[str]) -> list[DocumentChunk]:
    all_chunks = []

    for doc_id in document_ids:
        response = (
            supabase.table("document_chunks")
            .select("*")
            .eq("document_id", doc_id)
            .order("page_number", desc=False)
            .execute()
        )

        doc_chunks_data = response.data
        if not doc_chunks_data:
            print(f"NO DOCUMENT CHUNKS FOR DOC ID: {doc_id}")
            continue

        # Iterate through EVERY chunk in the document
        for chunk in doc_chunks_data:
            all_chunks.append(DocumentChunk(
                id=chunk["id"],
                document_id=chunk["document_id"],
                page_number=chunk["page_number"],
                section_header=chunk["section_header"],
                content=chunk["content"]
            ))

    return all_chunks
"""
args:
- documents: list[str] -> list of documents

returns:
- dict[str, str] -> dictionary mapping document ids to presigned urls
"""
def get_presigned_urls(documents: list[str]) -> dict[str, str]:
    presigned_urls = {}
    for document in documents:
        doc_id = document["id"]
        object_key = document["object_key"]

        presigned_url = s3.generate_presigned_url(
            ClientMethod='get_object',
            Params={
                'Bucket': BUCKET_NAME,
                'Key': object_key,
            },
            ExpiresIn=EXPIRATION_TIME 
        )

        if not presigned_url:
            print(f"Failed to generate presigned url for document {doc_id}")
            continue

        presigned_urls[doc_id] = presigned_url
    
    return presigned_urls


def generate_presigned_urls(set_id: UUID, documents_metadata: list[DocumentUploadMetadata]) -> GeneratePresignedUrlsResponse:
    response_documents = []
    documents_to_insert = []

    for document in documents_metadata:
        content_type = MIME_MAP.get(document.filetype.lower(), "application/pdf")

        document_id = str(uuid.uuid4())
        object_key = f"documents/{set_id}/{document_id}.{document.filetype}"
        
        # 1. Generate the presigned URL for uploading to R2
        presigned_url = s3.generate_presigned_url(
            ClientMethod='put_object',
            Params={
                'Bucket': BUCKET_NAME,
                'Key': object_key,
                'ContentType': content_type
            },
            ExpiresIn=EXPIRATION_TIME 
        )
        
        # 2. Create the document upload data
        upload_data = DocumentUploadData(
            document_id=document_id, 
            object_key=object_key, 
            presigned_url=presigned_url,
            status=DocumentStatus.UPLOADING.name
        )
        response_documents.append(upload_data)

        #  3. Create the document to insert into db
        documents_to_insert.append({
            "id": document_id,
            "set_id": set_id,
            "filename": document.filename,
            "filetype": document.filetype,
            "object_key": object_key,
            "status": DocumentStatus.UPLOADING.name,
        })

    # 4. Insert documents into db (strip our presigned_url)
    update_documents_in_db(documents_to_insert)

    # 5. Return the presigned urls
    return GeneratePresignedUrlsResponse(documents=response_documents)