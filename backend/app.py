from flask import Flask, request, jsonify
from flask_cors import CORS
from database import init_db, get_db, NewsArticle
from vector_store import vector_store
from functools import wraps
import os
import requests
import json

app = Flask(__name__)
CORS(app) # Enable CORS for frontend

# Initialize DB
init_db()

# Simple Auth Configuration
# In production, use environment variables. For this MVP, hardcoded as per spec.
ADMIN_USER = "admin"
ADMIN_PASS = "123456"
MOCK_TOKEN = "mock-token"

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token or token != f"Bearer {MOCK_TOKEN}":
             return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated_function

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    if not data:
        return jsonify({'error': 'Missing JSON body'}), 400

    username = data.get('username')
    password = data.get('password')

    if username == ADMIN_USER and password == ADMIN_PASS:
        return jsonify({'token': MOCK_TOKEN})
    else:
        return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/news/insert', methods=['POST'])
@login_required
def insert_news():
    data = request.json
    title = data.get('title')
    content = data.get('content')
    source = data.get('source', 'Unknown')

    if not title or not content:
        return jsonify({'error': 'Title and content are required'}), 400

    db = next(get_db())
    try:
        new_article = NewsArticle(title=title, content=content, source=source)
        db.add(new_article)
        db.commit()
        db.refresh(new_article)

        # Add to Vector Store
        # We use the content for embedding
        vector_store.add_document(content, new_article.id)

        return jsonify({'message': 'Article added successfully', 'id': new_article.id}), 201
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/news/search', methods=['POST'])
@login_required
def search_news():
    data = request.json
    query = data.get('query')

    if not query:
        return jsonify({'error': 'Query is required'}), 400

    try:
        # Search Vector Store
        # Returns list of (doc_id, score)
        results = vector_store.search(query, top_k=3)

        if not results:
             return jsonify([])

        doc_ids = [r[0] for r in results]
        scores = {r[0]: r[1] for r in results} # Map ID -> Score

        # Fetch details from DB
        db = next(get_db())
        articles = db.query(NewsArticle).filter(NewsArticle.id.in_(doc_ids)).all()

        response_data = []
        for article in articles:
            response_data.append({
                'id': article.id,
                'title': article.title,
                'content': article.content,
                'source': article.source,
                'score': scores.get(article.id, 0.0),
                'created_at': article.created_at.isoformat() if article.created_at else None
            })

        # Sort by score (asc for L2 distance, which means closer/better)
        response_data.sort(key=lambda x: x['score'])

        return jsonify(response_data)

    except Exception as e:
        print(f"Local RAG error: {str(e)}")
        # In case of fallback failure, we still want to return a 200 with an error message in chat
        return jsonify({'answer': f"Error during local search: {str(e)}"}), 200

@app.route('/api/news/delete', methods=['POST'])
@login_required
def delete_news():
    data = request.json
    article_id = data.get('id')

    if not article_id:
        return jsonify({'error': 'ID is required'}), 400

    db = next(get_db())
    try:
        article = db.query(NewsArticle).filter(NewsArticle.id == article_id).first()
        if not article:
            return jsonify({'error': 'Article not found'}), 404

        db.delete(article)
        db.commit()

        # Rebuild Vector Index
        # This is a heavy operation but safe for MVP with limited data
        all_articles = db.query(NewsArticle).all()
        vector_store.rebuild_index(all_articles)

        return jsonify({'message': 'Article deleted and index rebuilt'})
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/news/list', methods=['GET'])
@login_required
def list_news():
    db = next(get_db())
    try:
        # Descending order by created_at
        articles = db.query(NewsArticle).order_by(NewsArticle.created_at.desc()).all()
        return jsonify([a.to_dict() for a in articles])
    except Exception as e:
        print(f"Local RAG error: {str(e)}")
        # In case of fallback failure, we still want to return a 200 with an error message in chat
        return jsonify({'answer': f"Error during local search: {str(e)}"}), 200

@app.route('/api/stats', methods=['GET'])
# @login_required # Spec didn't explicitly demand auth for stats but implied. Let's keep it consistent.
def get_stats():
    # Simple stats: Top keywords (Mocked for now as per spec suggestion "dummy keywords or simple word frequency")
    # Real implementation would require NLP library like jieba or nltk

    # Mock data as requested in MVP
    stats = [
        {'keyword': 'AI', 'count': 120},
        {'keyword': 'Python', 'count': 85},
        {'keyword': 'RAG', 'count': 70},
        {'keyword': 'Vue', 'count': 45},
        {'keyword': 'Flask', 'count': 30},
        {'keyword': 'DeepSeek', 'count': 25},
        {'keyword': 'Ollama', 'count': 20},
        {'keyword': 'n8n', 'count': 15}
    ]
    return jsonify(stats)

@app.route('/api/chat', methods=['POST'])
@login_required
def chat():
    """
    Proxy for n8n chat webhook.
    Falls back to local RAG if n8n is unreachable or errors out (e.g. Auth error).
    """
    data = request.json
    question = data.get('question')
    n8n_url = data.get('n8n_url') # Frontend sends the configured URL

    if not question:
        return jsonify({'answer': 'Please ask a question.'}), 400

    # 1. Try n8n if URL is provided
    if n8n_url:
        try:
            # We call n8n from the backend, avoiding CORS issues
            # We do NOT send our backend token to n8n unless n8n expects it for ITS auth.
            # But the user issue was n8n calling US.
            # So here we just send the payload.
            print(f"Proxying chat request to n8n: {n8n_url}")
            # n8n may call local models (Ollama) which can take longer.
            response = requests.post(n8n_url, json={'question': question}, timeout=60)

            if response.status_code == 200:
                # Expecting JSON like { "output": "answer..." } or { "text": "answer..." }
                # or maybe just raw text?
                try:
                    res_json = response.json()
                    # Try to find the answer in common keys
                    answer = None
                    if isinstance(res_json, dict):
                         answer = res_json.get('output') or res_json.get('text') or res_json.get('answer') or res_json.get('response')

                    # If answer is still None or it's a dict/list that got stringified by mistake
                    if answer is None:
                        # Check if the entire json is a dict with one key that looks like a response
                        if isinstance(res_json, dict) and len(res_json) == 1:
                             answer = list(res_json.values())[0]
                        else:
                             answer = str(res_json)

                    return jsonify({'answer': answer})
                except:
                    # If not json, return text
                    return jsonify({'answer': response.text})
            else:
                print(f"n8n returned status {response.status_code}: {response.text}")
                # Fall through to local RAG
        except Exception as e:
            print(f"n8n connection failed: {str(e)}")
            # Fall through to local RAG

    # 2. Local RAG Fallback
    print("Falling back to local RAG search")
    try:
        # Search Vector Store
        results = vector_store.search(question, top_k=3)
        if not results:
             return jsonify({'answer': "I couldn't find any relevant news in the database (Local Search)."})

        doc_ids = [r[0] for r in results]
        db = next(get_db())
        articles = db.query(NewsArticle).filter(NewsArticle.id.in_(doc_ids)).all()

        if not articles:
             return jsonify({'answer': "I couldn't find any relevant news in the database (Local Search)."})

        # Construct a simple answer from the retrieved context
        context_str = "\n\n".join([f"Title: {a.title}\nContent: {a.content}" for a in articles])

        # Since we don't have an LLM here, we return the retrieved context as the "answer"
        # clearly marking it as search results.
        answer = f"I was unable to reach the AI agent, but here are the relevant news articles I found:\n\n"
        for i, a in enumerate(articles):
            answer += f"{i+1}. {a.title} (Source: {a.source})\n"

        return jsonify({'answer': answer})

    except Exception as e:
        print(f"Local RAG error: {str(e)}")
        # In case of fallback failure, we still want to return a 200 with an error message in chat
        return jsonify({'answer': f"Error during local search: {str(e)}"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
