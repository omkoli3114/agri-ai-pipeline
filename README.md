# KrishiMitra AI - Agricultural AI Pipeline

KrishiMitra AI is a minimal demo pipeline designed to assist farmers by providing AI-powered answers to their agricultural queries. It supports multiple input types (SMS, Voice, App) and tailored responses based on user categories (smartphone vs. keypad users).

## Architecture

The project consists of several components working together:
- **FastAPI Backend (`main.py`)**: Handles API requests, user profiles, and orchestrates the query pipeline.
- **Streamlit Frontend (`streamlit_app.py`)**: A web interface for testing and demonstrating the pipeline capabilities.
- **SQLite Database (`database.py`, `models.py`)**: Stores farmer profiles and preferences.
- **RAG Pipeline (`pipeline.py`, `vector_store.py`)**: Uses ChromaDB for vector search and retrieves relevant context for queries.
- **Generative AI Integration (`config.py`)**: Connects to Google's Generative AI models (Gemma/Gemini) to generate tailored answers. 

## Security Best Practices Implemented

Before committing to Git, the following security measures have been verified:
1. **No Hardcoded Secrets**: The application securely reads API keys via Environment Variables instead of storing them in the codebase.
2. **Ignored Local Data**: The `.gitignore` has been configured to exclude `*.db`, `*.sqlite`, and `chroma_db/` to prevent accidental uploads of local farmer data or large vector databases.
3. **Environment Variables Ignored**: The `.env` file is included in `.gitignore` so local secrets are not pushed.

## Prerequisites

- Python 3.9+
- A Google Gemini / Gemma API Key (Optional, but required for AI text generation)

## Setup & Installation

1. Clone the repository and navigate into the project directory:
   ```bash
   cd agri-ai-pipeline
   ```

2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure your API Key:
   The application securely looks for your API key in environment variables. You can set it in your system or create a `.env` file in the root directory:
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```
   *(Note: The application will still run and skip the AI generation step if an API key is not provided).*

## Running the Application

You will need to run both the FastAPI backend and the Streamlit frontend.

**1. Start the FastAPI Backend:**
```bash
python main.py
```
*(The backend runs on `http://localhost:8000`. You can view the API documentation at `http://localhost:8000/docs`)*

**2. Start the Streamlit Frontend (in a new terminal):**
```bash
streamlit run streamlit_app.py
```
*(The frontend will automatically open in your web browser)*
