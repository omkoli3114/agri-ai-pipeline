import chromadb
from chromadb.utils import embedding_functions

CHROMA_DATA_PATH = "./chroma_db"
client = chromadb.PersistentClient(path=CHROMA_DATA_PATH)

# Using sentence-transformers for local offline embeddings
sentence_transformer_ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

collection = client.get_or_create_collection(
    name="agri_docs",
    embedding_function=sentence_transformer_ef
)

# Initial agricultural docs to populate the vector store
INITIAL_DOCS = [
    {
        "id": "doc1",
        "text": "Onion price in Pune market on 2025-08-01 was INR 1200 per quintal.",
        "metadata": {"source": "Agmarknet", "category": "market_price"}
    },
    {
        "id": "doc2",
        "text": "Rain forecast for Pune district: 70% chance of rain in next 48 hours.",
        "metadata": {"source": "IMD", "category": "weather"}
    },
    {
        "id": "doc3",
        "text": "To manage cotton pests after rain, drain water from fields, use neem oil spray (5%) and consult local extension before chemical application.",
        "metadata": {"source": "KVK", "category": "pest_management"}
    },
    {
        "id": "doc4",
        "text": "Wheat sowing in Punjab usually begins in early November. Recommended varieties for late sowing include PBW 752 and HD 3059.",
        "metadata": {"source": "ICAR", "category": "crop_advisory"}
    }
]

def ingest_initial_docs():
    """Populate ChromaDB with base documents if empty."""
    if collection.count() == 0:
        docs = [d["text"] for d in INITIAL_DOCS]
        ids = [d["id"] for d in INITIAL_DOCS]
        metadatas = [d["metadata"] for d in INITIAL_DOCS]
        collection.add(
            documents=docs,
            ids=ids,
            metadatas=metadatas
        )

def search_documents(query: str, n_results: int = 3):
    """Search for relevant documents."""
    results = collection.query(
        query_texts=[query],
        n_results=n_results
    )
    
    docs = []
    # Chroma returns a list of lists for documents, metadatas
    if results['documents'] and len(results['documents'][0]) > 0:
        for i in range(len(results['documents'][0])):
            docs.append({
                "text": results['documents'][0][i],
                "source": results['metadatas'][0][i].get("source", "Unknown") if results['metadatas'] else "Unknown",
                "summary": results['documents'][0][i][:50] + "..." # basic summary fallback
            })
    return docs

# Populate on startup
ingest_initial_docs()
