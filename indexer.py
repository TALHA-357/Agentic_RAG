# indexer.py
import os
import numpy as np
import faiss
from rank_bm25 import BM25Okapi
from concurrent.futures import ThreadPoolExecutor

from config import *
from loaders import (load_txt, load_pdf, load_docx, load_csv, load_xlsx,
                     load_html, load_md, load_json)
from chunking import chunk_text
from embeddings import get_embedding


def get_index_paths(user_id: str):
    """Return dict of index file paths for a user"""
    uid = str(user_id)
    base = INDEXES_BASE
    return {
        'index': os.path.join(base, f"{uid}_vector.index"),
        'chunks': os.path.join(base, f"{uid}_chunks.npy"),
        'metadata': os.path.join(base, f"{uid}_metadata.npy"),
    }


def load_or_create_index(user_id: str):
    """
    Load existing index/chunks/metadata or create empty ones.
    Returns: faiss_index, list_of_chunks, list_of_metadata, bm25, paths
    """
    paths = get_index_paths(user_id)
    dimension = 1536  # text-embedding-3-small → update if model changes

    if all(os.path.exists(p) for p in paths.values()):
        print(f"[INDEX] Loading existing index for user {user_id}")
        index = faiss.read_index(paths['index'])
        chunks = np.load(paths['chunks'], allow_pickle=True).tolist()
        metadata = np.load(paths['metadata'], allow_pickle=True).tolist()
    else:
        print(f"[INDEX] Creating new empty index for user {user_id}")
        index = faiss.IndexHNSWFlat(dimension, HNSW_M)
        index.hnsw.efConstruction = HNSW_EF_CONSTRUCTION
        chunks = []
        metadata = []

    # ✅ SAFE BM25 CREATION (fix for ZeroDivisionError)
    if len(chunks) > 0:
        tokenized_chunks = [c.lower().split() for c in chunks]
        bm25 = BM25Okapi(tokenized_chunks)
    else:
        bm25 = None

    return index, chunks, metadata, bm25, paths


def save_index(index, chunks, metadata, paths):
    """Save current state to disk"""
    faiss.write_index(index, paths['index'])
    np.save(paths['chunks'], np.array(chunks, dtype=object))
    np.save(paths['metadata'], np.array(metadata, dtype=object))
    print(f"[INDEX] Saved updated index for user")


def add_document_to_index(user_id: str, filepath: str):
    """
    Incrementally add one document's chunks to the index.
    Returns success bool and message.
    """
    try:
        index, chunks, metadata, bm25, paths = load_or_create_index(user_id)

        filename = os.path.basename(filepath)

        # Prevent duplicate filename
        existing_files = {m['filename'] for m in metadata}
        if filename in existing_files:
            return False, f"Document '{filename}' already exists. Delete it first."

        # Load content depending on extension
        ext = filename.lower()
        if ext.endswith('.txt'):
            pages = load_txt(filepath)
        elif ext.endswith('.pdf'):
            pages = load_pdf(filepath)
        elif ext.endswith('.docx'):
            pages = load_docx(filepath)
        elif ext.endswith('.csv'):
            pages = load_csv(filepath)
        elif ext.endswith('.xlsx'):
            pages = load_xlsx(filepath)
        elif ext.endswith('.html'):
            pages = load_html(filepath)
        elif ext.endswith('.md'):
            pages = load_md(filepath)
        elif ext.endswith('.json'):
            pages = load_json(filepath)
        else:
            return False, f"Unsupported file type: {ext}"

        new_chunks = []
        new_metadata = []

        for page in pages:
            page_chunks = chunk_text(page["text"])

            for i, chunk in enumerate(page_chunks):
                cleaned = chunk.strip()
                if not cleaned:
                    continue

                new_chunks.append(cleaned)
                new_metadata.append({
                    "filename": filename,
                    "page_number": page.get("page_number"),
                    "chunk_id": i
                })

        if not new_chunks:
            return False, "No content extracted from file."

        print(f"[INDEX] Embedding {len(new_chunks)} new chunks...")

        # Parallel embedding
        with ThreadPoolExecutor(max_workers=6) as executor:
            new_embeddings = list(executor.map(get_embedding, new_chunks))

        new_emb_matrix = np.array(new_embeddings).astype('float32')
        faiss.normalize_L2(new_emb_matrix)

        # Add to FAISS
        index.add(new_emb_matrix)

        # Append to lists
        chunks.extend(new_chunks)
        metadata.extend(new_metadata)

        # Rebuild BM25 safely
        if len(chunks) > 0:
            tokenized_chunks = [c.lower().split() for c in chunks]
            bm25 = BM25Okapi(tokenized_chunks)
        else:
            bm25 = None

        save_index(index, chunks, metadata, paths)

        return True, f"Added {len(new_chunks)} chunks from '{filename}'"

    except Exception as e:
        import traceback
        traceback.print_exc()
        return False, f"Error adding document: {str(e)}"


def remove_document_from_index(user_id: str, filename: str):
    """
    Remove all chunks belonging to a specific filename.
    Returns success bool and message.
    """
    try:
        index, chunks, metadata, bm25, paths = load_or_create_index(user_id)

        keep_indices = []
        removed_count = 0

        for i, meta in enumerate(metadata):
            if meta['filename'] != filename:
                keep_indices.append(i)
            else:
                removed_count += 1

        if removed_count == 0:
            return False, f"No document named '{filename}' found in index."

        new_chunks = [chunks[i] for i in keep_indices]
        new_metadata = [metadata[i] for i in keep_indices]

        if not new_chunks:
            dimension = 1536
            new_index = faiss.IndexHNSWFlat(dimension, HNSW_M)
            new_index.hnsw.efConstruction = HNSW_EF_CONSTRUCTION
        else:
            with ThreadPoolExecutor(max_workers=6) as executor:
                embeddings = list(executor.map(get_embedding, new_chunks))

            emb_matrix = np.array(embeddings).astype('float32')
            faiss.normalize_L2(emb_matrix)

            new_index = faiss.IndexHNSWFlat(emb_matrix.shape[1], HNSW_M)
            new_index.hnsw.efConstruction = HNSW_EF_CONSTRUCTION
            new_index.add(emb_matrix)

        # ✅ SAFE BM25 rebuild
        if len(new_chunks) > 0:
            tokenized = [c.lower().split() for c in new_chunks]
            new_bm25 = BM25Okapi(tokenized)
        else:
            new_bm25 = None

        save_index(new_index, new_chunks, new_metadata, paths)

        return True, f"Removed {removed_count} chunks of '{filename}'"

    except Exception as e:
        import traceback
        traceback.print_exc()
        return False, f"Error removing document: {str(e)}"