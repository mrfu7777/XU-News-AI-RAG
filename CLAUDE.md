# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview
`xu-ai-news-rag` is a lightweight RAG (Retrieval-Augmented Generation) system for news collection and QA.
- **Backend**: Python Flask + SQLite + FAISS (Vector Store) + SentenceTransformers.
- **Frontend**: Vue 3 + Element Plus + Vite.
- **Data Flow**: n8n handles data ingestion (collects news -> calls backend to store) and RAG logic (receives query -> calls backend to search -> calls Ollama to answer).

## Build & Run Commands

### Backend
- **Environment**: Python 3.9+
- **Install Dependencies**: `pip install -r backend/requirements.txt`
- **Run Development Server**: `cd backend && python app.py` (Runs on port 5000)
- **Data Location**: `backend/data/` (Contains `news.db` and `faiss_index.bin`)

### Frontend
- **Environment**: Node.js (Latest LTS recommended)
- **Install Dependencies**: `cd frontend && npm install`
- **Run Development Server**: `cd frontend && npm run dev`
- **Build for Production**: `cd frontend && npm run build`

## Architecture & Code Structure

### Backend (`backend/`)
- `app.py`: Main Flask application entry point. Defines API routes (`/api/news/*`, `/api/login`).
- `database.py`: SQLAlchemy setup and `NewsArticle` model definition (SQLite).
- `vector_store.py`: FAISS wrapper for vector operations using `sentence-transformers` (`all-MiniLM-L6-v2`). Handles adding, searching, and rebuilding indexes.
- `data/`: Directory for persistent storage (`news.db`, `faiss_index.bin`).

### Frontend (`frontend/`)
- `src/api/`: Axios configuration for communicating with the Flask backend.
- `src/views/`: Page components (`LoginView.vue`, `DashboardView.vue`).
- `src/components/`: Reusable UI components.
- `src/router/`: Vue Router configuration.

## Key Workflows
1. **Data Ingestion**: External system (n8n) POSTs to `/api/news/insert`. Backend saves text to SQLite and vector to FAISS.
2. **Search**: External system (n8n) or Frontend POSTs to `/api/news/search`. Backend queries FAISS for IDs, then SQLite for content.
3. **Chat**: Frontend sends user query to n8n Webhook (NOT directly to backend LLM). n8n handles the RAG flow.

## Coding Guidelines
- **Python**: Follow PEP 8. Use type hints where helpful.
- **Vue**: Use Composition API with `<script setup>`.
- **API**: Returns JSON. Authentication via simple hardcoded token mechanism for MVP.
- **Vector Store**: The FAISS index is flat (IndexFlatL2) and runs on CPU. It must be kept in sync with SQLite (rebuild on delete).
