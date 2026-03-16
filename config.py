USER_DOCUMENTS_BASE = "user_documents"
INDEXES_BASE = "indexes"
DB_FILE = "rag_memory.db"

EMBEDDING_MODEL = "text-embedding-3-small"
CHAT_MODEL = "gpt-5-mini"

CHUNK_SIZE = 400
CHUNK_OVERLAP = 50

ALPHA = 0.7   # FAISS weight
BETA = 0.3    # BM25 weight

HNSW_M = 32
HNSW_EF_CONSTRUCTION = 200
TOP_K = 5