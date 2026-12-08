from app.clients import get_openai_client

openai_client = get_openai_client()

def generate_embeddings(texts: list[str]) -> list[list[float]]:
    response = openai_client.embeddings.create(
        input=texts,
        model="text-embedding-3-large"
    )
    
    return response.data