"""
Vector store for regulatory / operational retrieval.

Dev: ChromaDB, embedded, persisted to disk (settings.chroma_persist_dir).
Advanced/scale: swap VECTOR_BACKEND=milvus and point MILVUS_URI at a running
Milvus cluster — see get_vectorstore() below for the swap point. The rest of the
codebase (retrieve_context) doesn't need to change either way.

Imports of chromadb/langchain-huggingface are deliberately local to each function
rather than top-of-file: they pull in sentence-transformers/torch, which is a
heavy chain best paid for only when actually used (e.g. not during unit tests
that monkeypatch retrieve_context entirely).
"""
from app.config import settings
from app.data_sources.regulations import REGULATORY_DOCUMENTS

_embeddings = None
_vectorstore = None


def get_embeddings():
    global _embeddings
    if _embeddings is None:
        from langchain_huggingface import HuggingFaceEmbeddings

        _embeddings = HuggingFaceEmbeddings(model_name=settings.embedding_model)
    return _embeddings


def get_vectorstore():
    global _vectorstore
    if _vectorstore is not None:
        return _vectorstore

    if settings.vector_backend == "milvus":
        # Advanced path — requires `pip install langchain-milvus pymilvus`
        from langchain_milvus import Milvus

        _vectorstore = Milvus(
            embedding_function=get_embeddings(),
            collection_name="aerosync_regulations",
            connection_args={"uri": settings.milvus_uri},
        )
    else:
        from langchain_chroma import Chroma

        _vectorstore = Chroma(
            collection_name="aerosync_regulations",
            embedding_function=get_embeddings(),
            persist_directory=settings.chroma_persist_dir,
        )
    return _vectorstore


def ingest_regulations(force: bool = False) -> int:
    """Idempotent ingestion — safe to call on every startup."""
    from langchain.docstore.document import Document

    vs = get_vectorstore()
    try:
        existing = vs.get(ids=[d["id"] for d in REGULATORY_DOCUMENTS])
        if existing and existing.get("ids") and len(existing["ids"]) == len(REGULATORY_DOCUMENTS) and not force:
            return len(existing["ids"])
    except Exception:
        pass  # backend doesn't support .get() the same way (e.g. Milvus) — just (re)ingest

    docs = [
        Document(
            page_content=d["text"],
            metadata={"doc_id": d["id"], "title": d["title"], "source": d["source"]},
        )
        for d in REGULATORY_DOCUMENTS
    ]
    ids = [d["id"] for d in REGULATORY_DOCUMENTS]
    vs.add_documents(docs, ids=ids)
    return len(docs)


def retrieve_context(query: str, k: int = 3) -> list[dict]:
    vs = get_vectorstore()
    results = vs.similarity_search(query, k=k)
    return [
        {
            "title": r.metadata.get("title"),
            "text": r.page_content,
            "source": r.metadata.get("source"),
        }
        for r in results
    ]
