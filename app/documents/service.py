from app.documents.schemas.requests import DocumentUploadMetadata
from app.documents.schemas.responses import GeneratePresignedUrlsResponse, DocumentUploadData

from app.study_sets.service import update_study_set_status
from app.global_schemas.creation_states import DocumentStatus 
from app.clients import get_s3_client, get_supabase_client

from uuid import UUID
import uuid, os

MIME_MAP = {
    "pdf": "application/pdf",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

supabase = get_supabase_client()
s3 = get_s3_client()

def update_documents_in_db(documents: list):
    supabase.table("documents").upsert(documents, on_conflict="id").execute()

def generate_presigned_urls(set_id: UUID, documents_metadata: list[DocumentUploadMetadata]) -> GeneratePresignedUrlsResponse:
    bucket_name = os.getenv("CLOUDFLARE_BUCKET_NAME")
    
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
                'Bucket': bucket_name,
                'Key': object_key,
                'ContentType': content_type
            },
            ExpiresIn=3600 # URL expires in 1 hour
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