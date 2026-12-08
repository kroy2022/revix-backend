from uuid import UUID
from app.clients import get_supabase_client, get_groq_client
import json
from app.study_sets.workflows.prompts import order_files_prompt
from app.documents.service import get_presigned_urls, update_document_chunks_in_db, update_document_status
from app.documents.extraction.pdf import extract_pdf_chunks
from app.global_schemas.creation_states import DocumentStatus
from app.documents.embeddings import generate_embeddings
from app.documents.vector_storage import build_upstash_payload, upsert_vectors
from app.documents.schemas.helpers import Document
from app.study_sets.service import update_study_set_status
from app.global_schemas.creation_states import StudySetStatus

supabase = get_supabase_client()
groq = get_groq_client()

def get_document_chunks_for_documents(document_ids):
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

        # Iterate through EVERY chunk in the document, not just [0]
        for chunk in doc_chunks_data:
            all_chunks.append({
                "id": chunk["id"],
                "document_id": chunk["document_id"],
                "page_number": chunk["page_number"],
                "section_header": chunk["section_header"],
                "content": chunk["content"]
            })

    return all_chunks

def get_documents_for_set(set_id) -> list[Document]:
  document_data = supabase.table("documents").select("*").eq("set_id", set_id).execute()
  print(f"Document data: {document_data}")
  document = document_data.data

  if not document:
    print(f"NO DOCUMENT DATA: {document_data}")
    return None

  documents = []
  for doc in document:
    documents.append(Document(
      id=doc["id"],
      set_id=doc["set_id"],
      filename=doc["filename"],
      filetype=doc["filetype"],
      object_key=doc["object_key"],
      status=doc["status"]
    ))

  return documents

# could we add an uploaded order to the intents to weight ordering??
def get_file_order(filenames):
  """
  Returns:
  {{
    "is_sequential": true or false,
    "order": ["file_a", "file_b"],
    "unordered": ["file_c"],
    "reason": "one short sentence explaining the decision"
  }}
  """
  completion = groq.chat.completions.create(
      model="openai/gpt-oss-20b",
      messages=[
        {
          "role": "system",
          "content": order_files_prompt
        },
        {
          "role": "user",
          "content": f"Filenames: {filenames}"
        }
      ],
      temperature=0.75,
      max_completion_tokens=2048,
      top_p=1,
      reasoning_effort="medium",
      stream=False,
      response_format={"type": "json_object"},
      stop=None
  )

  file_order = json.loads(completion.choices[0].message.content)
  print(f"Type of file order: {type(file_order)}")
  print(f"File order: {file_order}")
  return file_order

def get_sorted_documents(documents: list[Document], documents_order) -> list[Document]:
    new_documents = []
    if documents_order["is_sequential"]:
        new_documents.extend(documents_order["order"])

    new_documents.extend(documents_order["unordered"])
    print(f"New documents: {new_documents}")


    # Create document objects with new order
    sorted_documents = []
    for filename in new_documents:
        for doc in documents:
            if doc.filename == filename:
                sorted_documents.append(doc)
                break
        else:
            # fallback to default if error
            print(f"Filename didnt match sorted file model response name")
            return new_documents
    
    print(f"Sorted documents: {sorted_documents}")
    return sorted_documents

def perform_document_processing(set_id, documents: list[Document]) -> bool:
    try:
      # 1. See if files can be ordered sequentially
      filenames = [doc.filename for doc in documents]
      documents_order = get_file_order(filenames)

      # 2. Create document objects with new order
      sorted_documents: list[Document] = get_sorted_documents(documents, documents_order)

      for document in sorted_documents:
        # 3. Extract text from documents 
        texts_to_embed, document_chunks_payload = extract_pdf_chunks(document)

        if not texts_to_embed or not document_chunks_payload:
          print(f"Failed to extract text from document {document['id']}")
          return False
        
        # 4. Generate embeddings for documents
        embeddings = generate_embeddings(texts_to_embed)

        # 5. Build Upstash Payload using matching IDs
        upstash_vectors_payload = build_upstash_payload(set_id, document_chunks_payload, embeddings)

        # 6. Add document chunks to DB
        update_document_chunks_in_db(document_chunks_payload)

        # 7. Upsert vectors and metadata to Upstash
        upsert_vectors(upstash_vectors_payload)

        # 8. Mark document as completed
        update_document_status([document], DocumentStatus.COMPLETED.name)
        print(f"Document {document['id']} processed successfully.")

      return True

    except Exception as e:
      print(f"Error performing document processing: {str(e)}")
      return False

def process_set_controller(set_id: UUID) :
    # 1. Get all documents for the set
    documents: list[Document] = get_documents_for_set(set_id)

    # 2. Get presigned urls for documents
    presigned_urls = get_presigned_urls(documents)
    for document in documents:
      document.url = presigned_urls.get(document.id, None)
      if not document.url:
        print(f"Failed to get presigned url for document {document.id}")
    
    # 3. Perform document processing
    success = perform_document_processing(set_id, documents)

    if not success:
      print(f"Failed to process set {set_id}")
      return False
    
    # Change study set status to now check set rather than documents
    update_study_set_status(set_id, StudySetStatus.GENERATING_TOPICS.name)

    # 4. Perform topic generation
    