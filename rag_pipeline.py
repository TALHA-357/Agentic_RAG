# rag_pipeline.py
"""
Core RAG (Retrieval-Augmented Generation) logic for the SaaS application.
Uses hybrid FAISS + BM25 retrieval + conversation memory + strict grounding.
"""

import numpy as np
import faiss
from config import (
    ALPHA,          # FAISS weight in hybrid score
    BETA,           # BM25 weight in hybrid score
    TOP_K,
    CHAT_MODEL,
    EMBEDDING_MODEL
)
from embeddings import get_embedding, get_chat_completion
from database import load_recent_history, save_turn
from indexer import load_or_create_index   # ← updated import (incremental version)


def ask_question(question: str, user_id: str, k: int = TOP_K) -> tuple[str, str]:
    """
    Main entry point for asking a question using RAG.
    
    Args:
        question: User's current question
        user_id: Unique user identifier (string)
        k: Number of top chunks to retrieve (default from config)
    
    Returns:
        (answer: str, source_info: str)
    """
    # ────────────────────────────────────────────────
    # 1. Load the user's index (incremental version)
    # ────────────────────────────────────────────────
    index, chunks, metadata, bm25, _ = load_or_create_index(user_id)

    if len(chunks) == 0:
        return (
            "No documents have been uploaded yet. Please upload some files first.",
            "No sources available"
        )

    # ────────────────────────────────────────────────
    # 2. Retrieve top-k candidates (hybrid FAISS + BM25)
    # ────────────────────────────────────────────────
    # FAISS dense retrieval
    question_embedding = np.array([get_embedding(question)]).astype("float32")
    faiss.normalize_L2(question_embedding)
    faiss_scores, faiss_indices = index.search(question_embedding, k)
    faiss_scores = faiss_scores[0]
    faiss_indices = faiss_indices[0]

    # BM25 sparse retrieval
    tokenized_query = question.lower().split()
    bm25_scores = bm25.get_scores(tokenized_query)
    bm25_top_indices = np.argsort(bm25_scores)[-k:][::-1]

    # ────────────────────────────────────────────────
    # 3. Combine scores (weighted hybrid)
    # ────────────────────────────────────────────────
    combined_scores = {}
    
    # Add FAISS contributions
    for score, idx in zip(faiss_scores, faiss_indices):
        if idx == -1:  # invalid index
            continue
        combined_scores[idx] = combined_scores.get(idx, 0) + ALPHA * float(score)

    # Normalize BM25 scores and add
    bm25_max = max(bm25_scores) if np.any(bm25_scores) else 1.0
    for idx in bm25_top_indices:
        if bm25_scores[idx] == 0:
            continue
        combined_scores[idx] = combined_scores.get(idx, 0) + BETA * (bm25_scores[idx] / bm25_max)

    # Get final top-k indices (highest combined score)
    final_indices = sorted(
        combined_scores.keys(),
        key=combined_scores.get,
        reverse=True
    )[:k]

    # ────────────────────────────────────────────────
    # 4. Build context from retrieved chunks
    # ────────────────────────────────────────────────
    if not final_indices:
        retrieved_chunks = []
        context = ""
    else:
        retrieved_chunks = [chunks[idx] for idx in final_indices]
        context = "\n\n".join(retrieved_chunks)

    # ────────────────────────────────────────────────
    # 5. Load recent conversation history for context
    # ────────────────────────────────────────────────
    memory_text = load_recent_history(user_id)   # usually last 4 turns

    # ────────────────────────────────────────────────
    # 6. Build strict RAG prompt
    # ────────────────────────────────────────────────
    prompt = f"""
You are a highly reliable, retrieval-augmented AI assistant.

Rules:
1. You MUST only answer using the provided context from the documents and conversation history.
2. Do NOT use any outside knowledge or attempt to guess information not present in the context.
3. If the answer is unclear or not present, respond exactly: 
   "The provided documents do not contain enough information to answer this question."
4. You are aware of different document types, including PDFs, DOCX, CSV, Excel, JSON, HTML, Markdown, and scanned PDFs/images processed via OCR.
5. Respect structured content:
   - Tables → interpret as key-value pairs or bullet points when appropriate
   - Lists, headers, enumerated items should be preserved where relevant
6. Use previous conversation context to maintain coherence and avoid repetition.
7. Keep responses concise, informative, and strictly grounded in the retrieved chunks.
8. If multiple sources are relevant, combine them — but only summarize what the context explicitly states.
9. Use professional, factual, and neutral language.

Previous Conversation:
{memory_text}

Context:
{context}

Question:
{question}

Answer:
"""

    # ────────────────────────────────────────────────
    # 7. Get completion from LLM
    # ────────────────────────────────────────────────
    messages = [
        {"role": "system", "content": "You are a strictly grounded RAG assistant."},
        {"role": "user", "content": prompt}
    ]

    try:
        answer = get_chat_completion(messages, model=CHAT_MODEL)
    except Exception as e:
        answer = f"Error generating response: {str(e)}"

    # ────────────────────────────────────────────────
    # 8. Save the turn to database (for memory & history)
    # ────────────────────────────────────────────────
    save_turn(user_id, question, answer)

    # ────────────────────────────────────────────────
    # 9. Determine best source for attribution
    # ────────────────────────────────────────────────
    if final_indices:
        # Use the highest-scoring chunk's metadata
        best_idx = final_indices[0]
        best_meta = metadata[best_idx]
        filename = best_meta.get("filename", "Unknown")
        page = best_meta.get("page_number")
        source = f"{filename} (Page {page})" if page is not None else filename
    else:
        source = "No relevant sources found"

    return answer, source