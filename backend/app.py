from flask import Flask, request, jsonify
from flask_cors import CORS
from database import init_db, get_db, NewsArticle
from vector_store import vector_store
from functools import wraps
import os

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
        return jsonify({'error': str(e)}), 500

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
        return jsonify({'error': str(e)}), 500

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

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
