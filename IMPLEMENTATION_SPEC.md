
# IMPLEMENTATION_SPEC.md

## 1. Project Context (项目背景)

We are building a lightweight **RAG (Retrieval-Augmented Generation) System** called `xu-ai-news-rag`.
The system consists of a Python Flask backend (handling SQLite + FAISS) and a Vue 3 frontend.
**External Dependency:** An n8n instance (managed separately) will call our Backend APIs to insert data and retrieve answers.

**Your Goal:** Generate the complete source code for the **Backend** and **Frontend**. The user will handle Docker/Deployment.

## 2. Tech Stack (技术栈约束)

* **Backend:** Python 3.9+, Flask, SQLAlchemy (SQLite), FAISS (CPU version), sentence-transformers (for local embedding).
* **Frontend:** Vue 3 (Composition API), Vite, Element Plus, Axios.
* **AI/LLM:** The backend will NOT run the LLM. The LLM (Ollama) is external. However, the backend performs vector search.

## 3. Directory Structure (目录结构)

Please implement the project using this structure:

```text
xu-ai-news-rag/
├── backend/
│   ├── app.py                # Main Flask entry point
│   ├── database.py           # SQLite connection & Models
│   ├── vector_store.py       # FAISS wrapper (Add/Search/Delete)
│   ├── requirements.txt      # Python dependencies
│   └── data/                 # Folder to store news.db and faiss_index.bin
├── frontend/
│   ├── src/
│   │   ├── api/              # Axios instances
│   │   ├── components/       # ChatWindow.vue, NewsTable.vue
│   │   ├── views/            # LoginView.vue, DashboardView.vue
│   │   └── App.vue
│   ├── package.json
│   └── vite.config.js

```

---

## 4. Backend Implementation Tasks

### Task 4.1: Database (SQLite)

Create `backend/database.py`.

* Use `SQLAlchemy`.
* Define a model `NewsArticle`:
* `id` (Integer, Primary Key)
* `title` (String)
* `content` (Text)
* `source` (String)
* `created_at` (DateTime, default=func.now())



### Task 4.2: Vector Store (FAISS)

Create `backend/vector_store.py`.

* **Library:** `faiss-cpu`, `sentence-transformers`.
* **Initialization:** Load `all-MiniLM-L6-v2` model. Check if `data/faiss_index.bin` exists; if so, load it; else, create a new `IndexFlatL2`.
* **Function `add_document(text, doc_id)`:** Encode text -> add to index -> save index to disk.
* **Function `search(query_text, top_k=3)`:** Encode query -> search index -> return list of `(doc_id, score)`.
* **Function `delete_document(doc_id)`:** *Simplification:* Since FAISS standard index doesn't support easy deletion by ID, just re-build the index from SQLite if needed, OR ignore FAISS deletion for this MVP (Soft delete in SQLite is enough). **Decision:** Implement a `rebuild_index()` function that iterates all SQLite records and recreates the FAISS index. Call this when deleting.

### Task 4.3: API Endpoints (Flask)

Create `backend/app.py`.

* **Global Config:** Secret key for simple Token auth.
* **Routes:**
* `POST /api/login`: Accept JSON `{username, password}`. Check against hardcoded `admin/123456`. Return `{token: "simple-mock-token"}`.
* `POST /api/news/insert`:
* Auth required.
* Accept `{title, content, source}`.
* Save to SQLite -> Get ID -> Call `vector_store.add_document`.
* Return success.


* `POST /api/news/search`:
* Auth required.
* Accept `{query}`.
* Call `vector_store.search` -> Get IDs -> Query SQLite for details.
* Return list: `[{id, title, content, score, source}, ...]`.


* `POST /api/news/delete`:
* Auth required.
* Accept `{id}`.
* Delete from SQLite -> Call `vector_store.rebuild_index`.


* `GET /api/news/list`:
* Auth required. Return all articles (descending order).


* `GET /api/stats`:
* Return dummy keywords or simple word frequency count from SQLite content.





---

## 5. Frontend Implementation Tasks

### Task 5.1: Setup

* Initialize Vue 3 with Vite.
* Install `element-plus`, `axios`, `vue-router`.

### Task 5.2: Views & Components

* **LoginView.vue:** Simple card with User/Pass. On success, save Token to localStorage and push to `/dashboard`.
* **DashboardView.vue:**
* Layout: Sidebar (News Management, Chat, Stats).
* **Tab 1 (News Management):** Use `el-table` to show data from `GET /api/news/list`. Add a "Delete" button column.
* **Tab 2 (Stats):** Use a simple placeholder or `el-progress` bars to mock keyword stats.
* **Tab 3 (AI Chat):**
* Two bubbles: User (Right), AI (Left).
* **Logic:**
* User types message -> Click Send.
* **CRITICAL:** The frontend does NOT call the Backend API directly for chat. It calls the **n8n Webhook URL**.
* *Config:* Allow user to set `N8N_WEBHOOK_URL` in a settings modal or `.env`.
* *Fallback:* If you cannot implement the n8n webhook call, mock it by calling `POST /api/news/search` and displaying the raw search results as the "Answer" for debugging.







---

## 6. Execution Instructions for Claude

1. **Generate `backend/requirements.txt**` first.
2. **Generate Backend Code** (`database.py`, `vector_store.py`, `app.py`) ensuring the FAISS logic is robust.
3. **Generate Frontend Code** (Scaffold the project, create `api.js` for Axios, and the Vue files).
4. **Skip Dockerfiles** (User handles deployment).

Please start coding.