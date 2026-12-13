from functools import lru_cache

from .config import settings


@lru_cache(maxsize=1)
def collection():
    import chromadb

    client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
    return client.get_or_create_collection("documents")


@lru_cache(maxsize=1)
def encoder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def index(document_id: str, text: str):
    if not text.strip():
        return
    excerpt = text[:10000]
    vector = encoder().encode(excerpt).tolist()
    collection().upsert(ids=[document_id], documents=[excerpt], embeddings=[vector])


def semantic(query: str, limit: int = 20):
    vector = encoder().encode(query).tolist()
    return collection().query(query_embeddings=[vector], n_results=limit)["ids"][0]
