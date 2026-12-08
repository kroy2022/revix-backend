from app.clients import get_reducto_client
from app.documents.schemas.requests import DocumentStatus
from app.documents.service import update_documents_in_db
from app.documents.schemas.helpers import DocumentChunk, Document
import uuid

reducto_client = get_reducto_client()

def extract_pdf_chunks(file: Document) -> tuple[list[str], list[DocumentChunk]]:
    doc_id = file.id
    set_id = file.set_id
    url = file.url

    print(f"Processing Document: {doc_id}")

    # 1. Update document status to processing
    update_documents_in_db([{
        "id": doc_id,
        "status": DocumentStatus.PROCESSING.name
    }])

    # 2. Parse with Reducto
    reducto_response = reducto_client.parse.run(
        input=url,
        retrieval={
            "chunking": {"chunk_mode": "variable", "chunk_size": 1000},
            "embedding_optimized": True,
            "filter_blocks": ["Header", "Footer", "Page Number"]
        }
    )

    chunks = reducto_response.result.chunks
    if not chunks:
        # this chunk failed?? -> verify + add logs
        update_documents_in_db([{
            "id": doc_id,
            "status": DocumentStatus.FAILED.name
        }])
        print(f"Document {doc_id} failed to parse.")
        print(f"Reducto response: {reducto_response}")
        return None, None

    texts_to_embed = []
    document_chunks_payload = []

    # 3. Extract Metadata and Build Supabase Payload
    for chunk in chunks:
        text = chunk.embed
        texts_to_embed.append(text)

        # Safely get page number and section header
        page_num = chunk.blocks[0].bbox.page if hasattr(chunk, 'blocks') and len(chunk.blocks) > 0 else 1
        section_header = next((block.content for block in chunk.blocks if block.type == "Header"), None)

        # Generate a shared UUID for this specific chunk
        chunk_id = str(uuid.uuid4())

        document_chunks_payload.append(DocumentChunk(
            id=chunk_id,
            document_id=doc_id,
            page_number=page_num,
            section_header=section_header,
            content=text
        ))

    if not texts_to_embed:
        # No texts? Error => Verify + add logs
        update_documents_in_db([{
            "id": doc_id,
            "status": DocumentStatus.FAILED.name
        }])
        print(f"Document {doc_id} failed to extract text.")
        print(f"Document chunks payload: {document_chunks_payload}")
        return None, None

    return texts_to_embed, document_chunks_payload