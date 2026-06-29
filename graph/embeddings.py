import os
import numpy as np

class EmbeddingGenerator:
    def __init__(self, model_name: str = None):
        self.model_name = model_name or os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
        self.model = None
        try:
            from sentence_transformers import SentenceTransformer
            print(f"Loading embedding model: {self.model_name}...")
            self.model = SentenceTransformer(self.model_name)
            print("Model loaded successfully.")
        except Exception as e:
            print(f"Warning: Could not load sentence-transformers model '{self.model_name}' ({e}). Falling back to mock embeddings.")

    def get_embedding(self, text: str) -> list:
        if self.model is not None:
            try:
                embedding = self.model.encode(text)
                return embedding.tolist()
            except Exception as e:
                print(f"Error encoding text with SentenceTransformer: {e}. Using mock embedding.")
        
        # Mock embedding of 384 dimensions (dimension of all-MiniLM-L6-v2)
        # We use a stable seed based on the hash of the text so the same text yields the same embedding
        seed = abs(hash(text)) % (2**32)
        state = np.random.RandomState(seed)
        return state.uniform(-1.0, 1.0, 384).tolist()

# Singleton instance
embedding_client = EmbeddingGenerator()
