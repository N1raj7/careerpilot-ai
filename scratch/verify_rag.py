import os
from utils.vector_store import FAISSIndexManager
from config import logger

def test_rag_pipeline():
    logger.info("Initializing FAISS Index Manager for Study Notes...")
    
    # We use a dummy API Key for local initialization if env is missing
    # To run successfully, the user must have set GEMINI_API_KEY in .env
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY not found in environment. Skipping RAG integration test.")
        return
        
    manager = FAISSIndexManager(doc_type="test_notes", api_key=api_key)
    
    sample_text = (
        "REST stands for Representational State Transfer. It is an architectural style for designing networked applications. "
        "It relies on a stateless, client-server, cacheable communications protocol -- and in virtually all cases, the HTTP protocol is used. "
        "RESTful applications use HTTP requests to post data (create and/or update), read data (e.g., make queries), and delete data. "
        "REST uses HTTP methods explicitly: GET, POST, PUT, DELETE. "
        "In contrast, SOAP (Simple Object Access Protocol) is a protocol specification for exchanging structured information in the implementation of web services. "
        "SOAP relies heavily on XML schemas and defines strict messaging rules, whereas REST is more flexible and can use JSON, XML, or plain text."
    )
    
    logger.info("Building FAISS index on sample text...")
    success = manager.build_index(sample_text, chunk_size=200, overlap=30)
    if not success:
        logger.error("Failed to build index.")
        return
        
    logger.info("Index successfully built. Testing semantic search...")
    query = "difference between REST and SOAP"
    results = manager.similarity_search(query, k=2)
    
    logger.info(f"Query: '{query}'")
    for idx, (chunk, score) in enumerate(results):
        logger.info(f"Match {idx + 1} (Score/Distance: {score:.4f}):")
        logger.info(f"Content: '{chunk}'")

if __name__ == "__main__":
    test_rag_pipeline()
