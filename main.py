# main.py
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional
import uvicorn
from pipeline import process_query

app = FastAPI(title="KrishiMitra - Minimal Pipeline (demo)")

class QueryRequest(BaseModel):
    query: str
    input_type: Optional[str] = "sms"     # 'sms' or 'voice' or 'app'
    user_category: Optional[str] = "B"    # 'A' (smartphone) or 'B' (keypad)
    location: Optional[str] = None
    lang_hint: Optional[str] = None

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/query")
def query(req: QueryRequest):
    """
    Returns full pipeline trace as JSON so you can inspect each step while developing.
    """
    result = process_query(
        query=req.query,
        input_type=req.input_type,
        user_category=req.user_category,
        location=req.location,
        lang_hint=req.lang_hint
    )
    return result

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
