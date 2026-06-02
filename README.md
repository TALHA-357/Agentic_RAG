# RAG SaaS — Private Document Intelligence Platform

> **Ask questions. Get answers. Grounded strictly in your documents.**  
> A multi-tenant, production-ready Retrieval-Augmented Generation (RAG) platform built with Flask, OpenAI, FAISS, and BM25.

---
<img width="882" height="817" alt="image" src="https://github.com/user-attachments/assets/aa85f55c-6d74-4260-9a82-f147349b34ad" />
<img width="1852" height="914" alt="image" src="https://github.com/user-attachments/assets/45347e04-365f-4225-9eb8-4ffd741572e2" />


## ✨ Features

- 🔐 **Multi-Tenant Auth** — Per-user accounts with hashed passwords; fully isolated document spaces
- 📂 **Multi-Format Document Ingestion** — PDF (with OCR fallback), DOCX, TXT, CSV, XLSX, HTML, Markdown, JSON
- 🧠 **Hybrid Retrieval (FAISS + BM25)** — Dense vector search fused with sparse keyword search for best-of-both retrieval
- ⚡ **Incremental Indexing** — Add or remove individual documents without rebuilding the entire index
- 💬 **Conversation Memory** — Last N turns stored per user and injected into each prompt for coherent multi-turn conversations
- 🎯 **Strict RAG Grounding** — The LLM is instructed to answer only from retrieved context; hallucinates nothing
- 🌙 **Modern Dark UI** — Responsive chat interface with sidebar file manager, built with Tailwind CSS
- 🚀 **HNSW Index** — Fast approximate nearest-neighbor search via FAISS `IndexHNSWFlat`

---

## 🏗️ Architecture

```
User Browser
     │
     ▼
Flask App (app.py)
     │
     ├── Auth Routes      ─► SQLite (users, conversations)
     ├── /upload          ─► Loaders → Chunker → Embeddings → FAISS Index
     ├── /delete          ─► Remove chunks → Rebuild FAISS Index
     └── /ask             ─► RAG Pipeline
                                  │
                    ┌─────────────┴─────────────┐
                    ▼                           ▼
             FAISS (dense)              BM25 (sparse)
                    │                           │
                    └──────── Hybrid Merge ──────┘
                                    │
                              Top-K Chunks
                                    │
                          Conversation Memory
                                    │
                            OpenAI Chat API
                                    │
                               Answer + Source
```

---

## 📁 Project Structure

```
.
├── app.py                # Flask routes & application entry point
├── config.py             # All hyperparameters and model configs
├── rag_pipeline.py       # Core RAG logic: retrieve → fuse → generate
├── indexer.py            # Incremental FAISS index management (add/remove docs)
├── embeddings.py         # OpenAI embedding + chat completion wrappers
├── chunking.py           # Token-aware chunking with tiktoken
├── loaders.py            # Document parsers for all supported file types
├── database.py           # SQLite helpers: users, conversations, history
├── requirements.txt      # Python dependencies
├── templates/
│   ├── base.html         # Base Jinja2 layout
│   ├── chat.html         # Main chat interface
│   ├── login.html        # Sign-in page
│   └── register.html     # Registration page
└── static/
    ├── css/style.css     # Custom scrollbar + transitions
    └── js/app.js         # Frontend logic: chat, uploads, file manager
```

---

## ⚙️ Configuration (`config.py`)

| Parameter             | Default                    | Description                              |
|-----------------------|----------------------------|------------------------------------------|
| `EMBEDDING_MODEL`     | `text-embedding-3-small`   | OpenAI embedding model                   |
| `CHAT_MODEL`          | `gpt-4o-mini`              | OpenAI chat model for generation         |
| `CHUNK_SIZE`          | `400`                      | Max tokens per chunk                     |
| `CHUNK_OVERLAP`       | `50`                       | Token overlap between consecutive chunks |
| `ALPHA`               | `0.7`                      | Weight for FAISS scores in hybrid search |
| `BETA`                | `0.3`                      | Weight for BM25 scores in hybrid search  |
| `TOP_K`               | `5`                        | Number of chunks to retrieve             |
| `HNSW_M`              | `32`                       | HNSW graph connectivity parameter        |
| `HNSW_EF_CONSTRUCTION`| `200`                      | HNSW build-time search width             |

---

## 🚀 Getting Started

### 1. Prerequisites

- Python 3.10+
- An [OpenAI API key](https://platform.openai.com/account/api-keys)
- `poppler` installed (for PDF-to-image OCR fallback)
- `tesseract-ocr` installed (for OCR on scanned PDFs and images)

```bash
# Ubuntu / Debian
sudo apt-get install -y poppler-utils tesseract-ocr

# macOS (Homebrew)
brew install poppler tesseract
```

### 2. Clone the Repository

```bash
git clone https://github.com/your-username/rag-saas.git
cd rag-saas
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Environment Variables

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=sk-your-openai-api-key-here
```

### 5. Run the Application

```bash
python app.py
```

Visit `http://localhost:5000` in your browser.

---

## 🖥️ Usage

1. **Register** a new account at `/register`
2. **Log in** at `/login`
3. **Upload documents** using the sidebar — supported formats: `.pdf`, `.docx`, `.txt`, `.csv`, `.xlsx`, `.html`, `.md`, `.json`
4. **Ask questions** in the chat input — answers are strictly grounded in your uploaded documents
5. **Delete documents** by hovering over a file in the sidebar and clicking ×
6. **Log out** from the footer of the sidebar

---

## 🔍 How the RAG Pipeline Works

1. **Ingestion** — Uploaded documents are parsed by format-specific loaders and split into token-aware chunks using `tiktoken`
2. **Embedding** — Each chunk is embedded via OpenAI's `text-embedding-3-small` (parallelized with `ThreadPoolExecutor`)
3. **Indexing** — Embeddings are stored in a per-user FAISS `IndexHNSWFlat`; chunk text and metadata are stored as `.npy` files
4. **Retrieval** — At query time, both FAISS (cosine similarity) and BM25 (TF-IDF keyword match) scores are computed and fused using a weighted sum: `score = α × faiss + β × bm25`
5. **Generation** — Top-K chunks + recent conversation history are injected into a strictly grounded system prompt; OpenAI generates the final answer
6. **Memory** — Every Q&A turn is persisted in SQLite and the last 4 turns are prepended to each new prompt

---

## 🔒 Security Notes

- Passwords are hashed using `werkzeug.security` (PBKDF2-SHA256)
- Each user's documents and indexes are fully isolated by `user_id`
- The Flask `secret_key` in `app.py` **must be changed** before any production deployment
- No user can access another user's data or index

---

## 📦 Supported File Types

| Format      | Loader Method    | Notes                                      |
|-------------|------------------|--------------------------------------------|
| `.pdf`      | `load_pdf()`     | Text extraction + OCR fallback via Tesseract |
| `.docx`     | `load_docx()`    | Paragraphs, tables, headers, footers        |
| `.txt`      | `load_txt()`     | Plain UTF-8 text                            |
| `.csv`      | `load_csv()`     | Each row as a key-value text block          |
| `.xlsx`     | `load_xlsx()`    | All sheets, each row as text               |
| `.html`     | `load_html()`    | BeautifulSoup text extraction              |
| `.md`       | `load_md()`      | Raw Markdown text                          |
| `.json`     | `load_json()`    | Recursive key-value parsing                |

---

## 🧰 Tech Stack

| Layer        | Technology                              |
|--------------|-----------------------------------------|
| Backend      | Flask 3.x                               |
| LLM / Embeds | OpenAI API (`gpt-4o-mini`, `text-embedding-3-small`) |
| Vector Search| FAISS (`IndexHNSWFlat`)                 |
| Keyword Search| `rank-bm25` (BM25Okapi)               |
| Tokenization | `tiktoken` (cl100k_base)               |
| Database     | SQLite (via `sqlite3`)                  |
| Frontend     | Tailwind CSS + Vanilla JS               |
| Auth         | Werkzeug password hashing + Flask sessions |
| PDF OCR      | `pdf2image` + `pytesseract`            |
| Doc Parsing  | `pypdf`, `python-docx`, `pandas`, `beautifulsoup4` |

---

## 🗺️ Roadmap

- [ ] Streaming responses (Server-Sent Events)
- [ ] Re-ranking with a cross-encoder model
- [ ] Multi-file source attribution per answer
- [ ] Usage analytics dashboard
- [ ] Docker + docker-compose deployment
- [ ] Support for `.pptx` and image files
- [ ] Admin panel for user management

---

## 🤝 Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you'd like to change.

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m 'feat: add my feature'`
4. Push to the branch: `git push origin feature/my-feature`
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

<p align="center">
  Built with ❤️ using Flask · FAISS · OpenAI · BM25
</p>
