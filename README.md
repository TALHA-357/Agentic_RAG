# 📚 DocuMind – Smart Local RAG for Your Documents

**Ask anything about your PDFs, Word docs, Excel sheets, CSVs, scanned images, Markdown, HTML, JSON…**  
100% local • hybrid vector + BM25 search • conversational memory • no cloud needed

<p align="center">
  <img src="https://miro.medium.com/v2/resize:fit:1200/1*eHoJ4Y5UAgt_T2YUSZ2D6Q.png" alt="RAG Architecture Overview" width="720">
  <br><em>Classic Retrieval-Augmented Generation flow — exactly what this project brings to your laptop</em>
</p>

<p align="center">
  <img src="https://learn.microsoft.com/en-us/windows/terminal/images/terminal-chat.png" alt="Clean terminal interface" width="580">
  <br><em>Simple, beautiful terminal experience — dark mode friendly ✨</em>
</p>

## 🔥 Why You'll Love It

- Supports **PDF** (text + scanned/OCR), **DOCX** (paragraphs + tables + headers/footers), **XLSX/CSV**, **TXT**, **MD**, **HTML**, **JSON**
- **Hybrid retrieval** — dense embeddings (OpenAI text-embedding-3-small) + sparse BM25 ranking
- Real **conversation history** (SQLite-backed, last 4 turns remembered)
- **Chunk caching** + **FAISS HNSW** index — fast even on CPU
- One-time indexing — then instant Q&A
- Strict grounding — answers only from your documents (or says so when clueless)
- Zero Docker / cloud dependency — just Python + your API key

## 🎯 Perfect For

- Personal knowledge base
- Research papers & technical docs
- Company policies, contracts, SOPs
- Legal / compliance / HR document Q&A
- Anyone tired of Ctrl+F in 47 PDFs

## 🚀 Quick Start (3 minutes)

1. Clone & install

```bash
git clone https://github.com/yourusername/documind.git
cd documind
pip install -r requirements.txt
