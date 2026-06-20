import os
import pickle
import numpy as np
import faiss
import google.generativeai as genai
from typing import List, Dict, Any, Tuple
from config import EMBEDDING_MODEL, FAISS_DIR, logger, get_api_key

def chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> List[str]:
    """
    Splits text into smaller chunks with overlap.
    """
    if not text:
        return []
    
    chunks = []
    start = 0
    text_len = len(text)
    
    while start < text_len:
        end = min(start + chunk_size, text_len)
        chunks.append(text[start:end])
        # Move forward by chunk_size - overlap
        start += chunk_size - overlap
        if start >= text_len or end == text_len:
            break
            
    return chunks

class FAISSIndexManager:
    """
    Manages building, saving, loading, and querying local FAISS vector stores.
    """
    def __init__(self, doc_type: str, api_key: str = None):
        """
        Args:
            doc_type: Type of document (e.g., 'resume', 'jd', 'study_notes')
            api_key: Optional Gemini API key. If not provided, will read from config.
        """
        self.doc_type = doc_type
        self.api_key = api_key or get_api_key()
        self.index_path = os.path.join(FAISS_DIR, f"{doc_type}_index.faiss")
        self.meta_path = os.path.join(FAISS_DIR, f"{doc_type}_metadata.pkl")
        self.index = None
        self.metadata = []  # List of chunk strings

        if self.api_key:
            genai.configure(api_key=self.api_key)

    def _get_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text string."""
        if not self.api_key:
            raise ValueError("Gemini API key is not configured.")
        
        # Configure dynamically in case the key changed
        genai.configure(api_key=self.api_key)
        
        response = genai.embed_content(
            model=f"models/{EMBEDDING_MODEL}",
            content=text,
            task_type="retrieval_document"
        )
        return response['embedding']

    def _get_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a batch of text strings."""
        if not self.api_key:
            raise ValueError("Gemini API key is not configured.")
        
        # Configure dynamically
        genai.configure(api_key=self.api_key)
        
        # Batch call
        response = genai.embed_content(
            model=f"models/{EMBEDDING_MODEL}",
            content=texts,
            task_type="retrieval_document"
        )
        return response['embedding']

    def build_index(self, text: str, chunk_size: int = 800, overlap: int = 100) -> bool:
        """
        Chunks text, generates embeddings, builds a FAISS index, and saves it.
        """
        try:
            chunks = chunk_text(text, chunk_size, overlap)
            if not chunks:
                logger.warning(f"No chunks created for document type '{self.doc_type}'")
                return False
            
            logger.info(f"Generating embeddings for {len(chunks)} chunks of '{self.doc_type}'...")
            embeddings = []
            
            # Generate embeddings in batches of 20 to prevent potential API rate limits/errors
            batch_size = 20
            for i in range(0, len(chunks), batch_size):
                batch_chunks = chunks[i:i + batch_size]
                batch_embs = self._get_embeddings_batch(batch_chunks)
                embeddings.extend(batch_embs)
                
            embeddings_np = np.array(embeddings).astype('float32')
            dimension = embeddings_np.shape[1]
            
            # Create L2 distance Index
            self.index = faiss.IndexFlatL2(dimension)
            self.index.add(embeddings_np)
            self.metadata = chunks
            
            self.save_index()
            logger.info(f"Successfully built and saved FAISS index for '{self.doc_type}'")
            return True
        except Exception as e:
            logger.error(f"Error building FAISS index for '{self.doc_type}': {e}")
            return False

    def save_index(self):
        """Saves FAISS index and metadata to disk."""
        if self.index is not None:
            faiss.write_index(self.index, self.index_path)
            with open(self.meta_path, 'wb') as f:
                pickle.dump(self.metadata, f)

    def load_index(self) -> bool:
        """Loads FAISS index and metadata from disk."""
        try:
            if os.path.exists(self.index_path) and os.path.exists(self.meta_path):
                self.index = faiss.read_index(self.index_path)
                with open(self.meta_path, 'rb') as f:
                    self.metadata = pickle.load(f)
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to load FAISS index for '{self.doc_type}': {e}")
            return False

    def similarity_search(self, query: str, k: int = 3) -> List[Tuple[str, float]]:
        """
        Performs semantic search on the local index.
        
        Returns:
            List[Tuple[str, float]]: List of tuples containing (chunk_text, distance)
        """
        if not self.load_index() and self.index is None:
            logger.warning(f"FAISS index for '{self.doc_type}' is empty or does not exist.")
            return []
            
        try:
            # Get query embedding
            query_emb = self._get_embedding(query)
            query_np = np.array([query_emb]).astype('float32')
            
            # Search
            distances, indices = self.index.search(query_np, k)
            
            results = []
            for i, idx in enumerate(indices[0]):
                if idx != -1 and idx < len(self.metadata):
                    results.append((self.metadata[idx], float(distances[0][i])))
                    
            return results
        except Exception as e:
            logger.error(f"Error executing similarity search on '{self.doc_type}': {e}")
            return []
