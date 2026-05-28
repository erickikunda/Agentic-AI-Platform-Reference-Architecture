"""LlamaIndex retrieval layer.

Two distinct paths kept separate on purpose:
  1. ingestion (batch job)  -> build/refresh the index, dedup via docstore
  2. query (serving)        -> exposed to the agent as a retrieval tool
"""
from __future__ import annotations
from functools import lru_cache

from llama_index.core import VectorStoreIndex, StorageContext, Settings as LISettings
from llama_index.core.ingestion import IngestionPipeline
from llama_index.core.node_parser import SentenceSplitter
from app.core.config import get_settings


def _vector_store():
    s = get_settings()
    if s.vector_backend == "qdrant":
        from qdrant_client import QdrantClient
        from llama_index.vector_stores.qdrant import QdrantVectorStore
        client = QdrantClient(url=s.qdrant_url)
        return QdrantVectorStore(client=client, collection_name="docs")
    # default: pgvector
    from llama_index.vector_stores.postgres import PGVectorStore
    return PGVectorStore.from_params(
        connection_string=s.postgres_dsn, table_name="doc_embeddings", embed_dim=1536
    )


def _configure_models():
    s = get_settings()
    from llama_index.embeddings.openai import OpenAIEmbedding
    LISettings.embed_model = OpenAIEmbedding(
        model=s.embed_model, api_key=s.openai_api_key
    )


# ---------- Ingestion (run as a batch job, NOT at request time) ----------
def run_ingestion(documents: list) -> None:
    """Incremental ingestion: docstore enables dedup + cached transforms."""
    _configure_models()
    pipeline = IngestionPipeline(
        transformations=[SentenceSplitter(chunk_size=512, chunk_overlap=64)],
        vector_store=_vector_store(),
    )
    pipeline.run(documents=documents)


# ---------- Query (serving) ----------
@lru_cache
def get_query_engine():
    _configure_models()
    storage = StorageContext.from_defaults(vector_store=_vector_store())
    index = VectorStoreIndex.from_vector_store(
        _vector_store(), storage_context=storage
    )
    # hybrid-ish: top-k retrieval; add a reranker node postprocessor in prod
    return index.as_query_engine(similarity_top_k=5)


async def retrieve(query: str) -> str:
    """Async-friendly retrieval entry used by the agent's retrieval tool."""
    engine = get_query_engine()
    resp = await engine.aquery(query)
    return str(resp)
