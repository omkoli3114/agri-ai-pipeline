# pipeline.py
# Lightweight pipeline with step-by-step outputs.
# If a Gemma/Gemini API key and google-genai lib are available, it will call the GenAI SDK.
# Otherwise it falls back to a small heuristic summarizer using internal docs.

import re
import logging
from typing import Dict, List, Any
from langdetect import detect, LangDetectException
from config import get_api_key, has_api_key, get_model_name

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("krishimitra.pipeline")

# Small built-in docset for demo. You can later point this to a proper doc store.
BUILTIN_DOCS = [
    {
        "id": "d1",
        "source": "Agmarknet",
        "text": "Onion price in Pune market on 2025-08-01 was INR 1200 per quintal.",
        "summary": "Onion price Pune 1200/qtl",
        "keywords": ["onion", "pune", "price"]
    },
    {
        "id": "d2",
        "source": "IMD",
        "text": "Rain forecast for Pune district: 70% chance of rain in next 48 hours.",
        "summary": "Pune rain 70% next 48h",
        "keywords": ["rain", "pune", "forecast"]
    },
    {
        "id": "d3",
        "source": "KVK",
        "text": "To manage cotton pests after rain, drain water from fields, use neem oil spray (5%) and consult local extension before chemical application.",
        "summary": "Cotton pest control after rain: drain water, neem spray 5%.",
        "keywords": ["cotton", "pest", "neem", "spray", "drain"]
    }
]

# ---------- Pipeline steps ----------
def capture_input(query: str, input_type: str) -> str:
    logger.info(f"[Step 1] Input captured (type={input_type}).")
    # In a real system we might save audio blobs for voice; here we just return text.
    return query.strip()

def detect_language_and_entities(text: str, hint_lang: str = None) -> Dict[str, Any]:
    # Language detection
    try:
        lang = hint_lang if hint_lang else detect(text)
    except LangDetectException:
        lang = "en"
    logger.info(f"[Step 2] Detected language: {lang}")

    # Very simple entity extraction (crops, pincode)
    low = text.lower()
    crops = []
    crop_keywords = ["rice", "wheat", "cotton", "onion", "tomato", "potato", "maize"]
    for c in crop_keywords:
        if c in low:
            crops.append(c)
    pincode_match = re.search(r"\b\d{6}\b", text)
    pincode = pincode_match.group(0) if pincode_match else None

    entities = {"crops": crops, "pincode": pincode}
    logger.info(f"[Step 2] Entities: {entities}")
    return {"language": lang, "entities": entities}

def retrieve_docs(query: str, docs: List[Dict] = None, top_k: int = 3) -> List[Dict]:
    # Very lightweight keyword matching ranker for demo.
    docs = docs or BUILTIN_DOCS
    q_tokens = set(re.findall(r"\w+", query.lower()))
    scored = []
    for d in docs:
        kw = set(d.get("keywords", [])) | set(re.findall(r"\w+", d.get("text", "").lower()))
        score = len(q_tokens & kw)
        scored.append((score, d))
    scored.sort(key=lambda x: x[0], reverse=True)
    results = [item for score, item in scored if score > 0][:top_k]
    # If no matches at all, return top K generic docs
    if not results:
        results = docs[:top_k]
    logger.info(f"[Step 3] Retrieved {len(results)} docs (top_k={top_k}).")
    return results

def build_prompt(query: str, nlu: Dict, docs: List[Dict], location: str = None) -> str:
    docs_block = "\n\n".join([f"DOC {i+1}: {d['text']}  (SOURCE: {d['source']})" for i, d in enumerate(docs)])
    prompt = (
        "You are KrishiMitra, an expert agricultural assistant for smallholder farmers in India.\n"
        "Use ONLY the facts given in RETRIEVED_DOCS. If you cannot answer conclusively, say 'I don't have enough information' and ask one clarifying question.\n\n"
        f"USER QUERY: {query}\n"
        f"LANGUAGE: {nlu.get('language')}\n"
        f"LOCATION: {location}\n\n"
        "RETRIEVED_DOCS:\n"
        f"{docs_block}\n\n"
        "Produce a short, one-line actionable recommendation (SHORT_ANSWER), then a 2-3 sentence EXPLANATION, then CITATIONS (comma-separated source names). Also produce an SMS-friendly version MAX 160 chars.\n"
    )
    return prompt

def call_gemma(prompt: str) -> Dict[str, str]:
    """
    Calls Gemma/Gemini via google-genai if API key & package available.
    Returns dict {'success':bool, 'model':..., 'text':... , 'error':...}
    """
    key = get_api_key()
    if not key:
        logger.info("[Step 4] No API key configured — skipping Gemma call.")
        return {"success": False, "error": "no_api_key", "text": None}

    try:
        # import inside function so pipeline can run without google-genai installed
        from google import genai
        client = genai.Client(api_key=key)
        model = get_model_name()
        logger.info(f"[Step 4] Calling Gemma model '{model}' (request sent).")
        resp = client.models.generate_content(model=model, contents=prompt)
        # SDK response exposes .text
        text = getattr(resp, "text", None)
        if text is None:
            # fallback to string representation
            text = str(resp)
        logger.info("[Step 4] Gemma returned response.")
        return {"success": True, "model": model, "text": text}
    except Exception as e:
        logger.exception("[Step 4] Gemma call failed (exception suppressed).")
        # Do not include sensitive data in error text
        return {"success": False, "error": "call_failed", "text": str(e)[:400]}

def heuristic_answer(docs: List[Dict]) -> Dict[str, str]:
    # Fallback summarizer: use top doc summary + citation
    top = docs[0]
    short = top.get("summary") or (top.get("text")[:120] + "...")
    explanation = f"Based on {top.get('source')}. Please consult local KVK for precise chemical recommendations."
    citations = [top.get("source")]
    sms = (short + " " + ("Source:" + top.get("source")))[:160]
    return {"short_answer": short, "explanation": explanation, "citations": citations, "sms_text": sms}

def parse_model_output(raw_text: str) -> Dict[str, Any]:
    """
    Try to parse a structured output from model. This is naive: we split into sections.
    For robust production, use structured output or function-calling features of the SDK.
    """
    if not raw_text:
        return {}
    lines = [l.strip() for l in raw_text.splitlines() if l.strip()]
    # Heuristic parsing: first non-empty line -> short answer, rest -> explanation, last line may contain SOURCE:
    short = lines[0] if lines else ""
    explanation = " ".join(lines[1:3]) if len(lines) > 1 else ""
    # find sources in text
    sources = re.findall(r"SOURCE:?\s*([A-Za-z0-9, &.-]+)", raw_text, flags=re.IGNORECASE)
    citations = sources if sources else []
    sms = (short + " " + (citations[0] if citations else ""))[:160]
    return {"short_answer": short, "explanation": explanation, "citations": citations, "sms_text": sms}

def process_query(query: str, input_type: str = "sms", user_category: str = "B", location: str = None, lang_hint: str = None) -> Dict[str, Any]:
    """
    Runs the full pipeline and returns a dict containing each step's output.
    """
    steps = {}
    # 1. Capture
    captured = capture_input(query, input_type)
    steps["capture"] = {"input_type": input_type, "captured_text": captured}

    # 2. NLU
    nlu = detect_language_and_entities(captured, hint_lang=lang_hint)
    steps["nlu"] = nlu

    # 3. Retrieval
    docs = retrieve_docs(captured)
    steps["retrieved_docs"] = docs

    # 4. Build prompt
    prompt = build_prompt(captured, nlu, docs, location)
    steps["prompt"] = prompt  # careful: prompt may be long

    # 5. Call Gemma (if configured) or fallback
    gemma_result = call_gemma(prompt)
    steps["model_call"] = {"used_api": has_api_key(), **({k:v for k,v in gemma_result.items() if k!='text' or gemma_result.get('success')})}

    if gemma_result.get("success"):
        parsed = parse_model_output(gemma_result.get("text", ""))
        steps["model_raw"] = gemma_result.get("text")
        steps["final_answer"] = parsed
    else:
        # fallback heuristic
        heur = heuristic_answer(docs)
        steps["model_raw"] = None
        steps["final_answer"] = heur

    # 6. Tailor for user category (e.g., shorten for SMS)
    sms_text = steps["final_answer"].get("sms_text", "")[:160]
    steps["delivery"] = {"sms_text": sms_text, "full_text": steps["final_answer"].get("short_answer") + " " + steps["final_answer"].get("explanation", "")}

    logger.info("[Pipeline] Completed processing query.")
    return steps
