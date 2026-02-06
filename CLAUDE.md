# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview
`xu-ai-news-rag` is a lightweight RAG (Retrieval-Augmented Generation) system.
- **Backend**: Python Flask + SQLite + FAISS (Vector Store) + SentenceTransformers.
- **Frontend**: Vue 3 + Element Plus + Vite.
- **Integration**: Designed to work with n8n for data ingestion and LLM orchestration.

## Development Environment

### Backend
- **Environment**: Python 3.9+
- **Setup**:
  ```bash
  cd backend
  python -m venv venv
  source venv/bin/activate  # or venv\Scripts\activate on Windows
  pip install -r requirements.txt
  ```
- **Run Server**:
  ```bash
  python app.py
  ```
  Runs on `http://localhost:5001`.
- **Database**: `backend/data/news.db` (SQLite) and `backend/data/faiss_index.bin` (FAISS).

### Frontend
- **Environment**: Node.js 16+
- **Setup**:
  ```bash
  cd frontend
  npm install
  ```
- **Run Dev Server**:
  ```bash
  npm run dev
  ```
  Runs on `http://localhost:3000`.
- **Build**:
  ```bash
  npm run build
  ```

## Architecture

### Backend Structure (`backend/`)
- `app.py`: Flask application entry point.
  - Routes: `/api/news/insert`, `/api/news/search`, `/api/news/list`, `/api/news/delete`, `/api/chat`, `/api/login`.
  - Uses manual session management (`SessionLocal`) to prevent connection leaks.
- `database.py`: SQLAlchemy setup and `NewsArticle` model.
- `vector_store.py`: FAISS wrapper using `sentence-transformers/all-MiniLM-L6-v2`.
  - Manages `IndexFlatL2` index and maps internal FAISS IDs to database IDs (`id_map`).
  - `rebuild_index`: Must be called when articles are deleted to keep indices in sync.

### Frontend Structure (`frontend/`)
- `src/`: Vue 3 source code.
- Uses `axios` for API communication.
- Uses `element-plus` for UI components.

## Key Workflows
1. **News Ingestion**:
   - External system (n8n) posts to `/api/news/insert`.
   - Backend saves to SQLite and updates FAISS index.
2. **Search**:
   - `/api/news/search` performs vector search in FAISS, then retrieves content from SQLite.
3. **Chat**:
   - `/api/chat` proxies requests to a configured n8n Webhook URL.
   - If n8n is unavailable, falls back to local RAG (keyword/vector search only).

## Coding Guidelines
- **Python**:
  - Follow PEP 8.
  - **Crucial**: Always manually close database sessions (`db.close()`) in `finally` blocks in Flask routes to avoid connection pool exhaustion.
- **Vue**:
  - Use Composition API (`<script setup>`).
- **Security**:
  - Simple Bearer token authentication (`MOCK_TOKEN`) is used for this MVP.
  - Do not commit real secrets if upgrading from this MVP structure.
