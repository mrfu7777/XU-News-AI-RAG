import os
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
import pickle

# Configuration (anchored to backend/)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
os.makedirs(DATA_DIR, exist_ok=True)

INDEX_FILE = os.path.join(DATA_DIR, 'faiss_index.bin')
ID_MAP_FILE = os.path.join(DATA_DIR, 'id_map.pkl')
MODEL_NAME = 'all-MiniLM-L6-v2'
EMBEDDING_DIM = 384

class VectorStore:
    def __init__(self):
        print(f"Loading embedding model: {MODEL_NAME}...")
        self.model = SentenceTransformer(MODEL_NAME)
        self.index = None
        self.id_map = {} # Maps internal FAISS ID (index) to Database ID (doc_id)
        self.id_map_file = ID_MAP_FILE
        self.load_index()

    def load_index(self):
        if os.path.exists(INDEX_FILE):
            print("Loading existing FAISS index...")
            self.index = faiss.read_index(INDEX_FILE)
            if os.path.exists(self.id_map_file):
                 with open(self.id_map_file, 'rb') as f:
                    self.id_map = pickle.load(f)
        else:
            print("Creating new FAISS index...")
            self.index = faiss.IndexFlatL2(EMBEDDING_DIM)
            self.id_map = {}

    def save_index(self):
        faiss.write_index(self.index, INDEX_FILE)
        with open(self.id_map_file, 'wb') as f:
            pickle.dump(self.id_map, f)

    def add_document(self, text, doc_id):
        """
        Encodes text and adds it to the index.
        """
        vector = self.model.encode([text])
        faiss.normalize_L2(vector) # Optional: normalize for cosine similarity if using IP index, but L2 is standard

        # FAISS IndexFlatL2 doesn't store IDs directly in the add() method in the way IDMap does
        # But we can keep track of count.
        # Ideally we use IndexIDMap, but for simplicity as requested, we map index->db_id manually

        current_idx = self.index.ntotal
        self.index.add(vector)
        self.id_map[current_idx] = doc_id
        self.save_index()

    def search(self, query_text, top_k=3):
        """
        Returns list of (doc_id, score)
        """
        if self.index.ntotal == 0:
            return []

        vector = self.model.encode([query_text])
        faiss.normalize_L2(vector)

        # D is distances, I is indices
        D, I = self.index.search(vector, k=min(top_k, self.index.ntotal))

        results = []
        for i, idx in enumerate(I[0]):
            if idx != -1 and idx in self.id_map:
                # For L2, lower distance is better.
                # If we want "similarity", we might want to convert or just return distance.
                # PRD mentions "similarity > 0.6".
                # all-MiniLM-L6-v2 + L2 distance isn't directly 0-1 similarity without normalization.
                # However, usually users treat L2 distance: 0 is identical.
                # If we used IndexFlatIP (Inner Product) with normalized vectors, it would be cosine similarity.
                # Let's stick to returning the raw score (distance) for now, or convert if needed.
                # Spec says "return list of (doc_id, score)".

                doc_id = self.id_map[idx]
                score = float(D[0][i])
                results.append((doc_id, score))

        return results

    def rebuild_index(self, articles):
        """
        Clears and rebuilds index from provided list of articles.
        articles: list of objects/dicts with 'content' and 'id'
        """
        print("Rebuilding FAISS index...")
        self.index = faiss.IndexFlatL2(EMBEDDING_DIM)
        self.id_map = {}

        if not articles:
            self.save_index()
            return

        texts = [a.content for a in articles]
        vectors = self.model.encode(texts)
        faiss.normalize_L2(vectors)

        self.index.add(vectors)

        for i, article in enumerate(articles):
            self.id_map[i] = article.id

        self.save_index()
        print(f"Rebuilt index with {len(articles)} documents.")

# Singleton instance
vector_store = VectorStore()
