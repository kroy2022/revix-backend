
from app.clients import get_upstash_client
from app.documents.schemas.helpers import DocumentChunk
from upstash_vector import Vector

upstash_index = get_upstash_client()


def fetch_vectors(document_ids_to_fetch: list[str]) -> list[Vector]:
    vectors = upstash_index.fetch(
        ids=document_ids_to_fetch,
        include_vectors=True,
        include_metadata=False,
        include_data=False,
    )
    print(f"Vectors fetched: {vectors}")
    return vectors

def upsert_vectors(vectors: list[Vector]) -> None:
    upstash_index.upsert(vectors=vectors)


def build_upstash_payload(set_id, document_id, document_chunks_payload: list[DocumentChunk], embeddings) -> list[Vector]:
    upstash_vectors_payload = []
    for i, embedding in enumerate(embeddings):
        matching_supabase_chunk = document_chunks_payload[i]
        upstash_vectors_payload.append(
            Vector(
                id=matching_supabase_chunk.id, # Tie Upstash vector to Supabase row
                vector=embedding,
                metadata={
                    "set_id": set_id,
                    "document_id": document_id,
                }
            )
        )

    print(f"Upstash vectors payload: {upstash_vectors_payload}")
    return upstash_vectors_payload