import os
import re
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
import pypdf
import requests

from config import DATA_DIR, GEMINI_API_KEY, GEMINI_MODEL, FALLBACK_MODELS
from database import get_setting

PDF_UPLOADS_DIR = DATA_DIR / "uploads"
PDF_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

# In-memory cache for parsed PDF documents
PDF_CACHE: Dict[str, Dict[str, Any]] = {}

def extract_pdf_data(filepath: str) -> Dict[str, Any]:
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {filepath}")

    reader = pypdf.PdfReader(str(path))
    pages = []
    full_text_list = []

    for idx, page in enumerate(reader.pages, 1):
        txt = page.extract_text() or ""
        # Clean excessive whitespace
        cleaned = re.sub(r"\s+", " ", txt).strip()
        pages.append({"page": idx, "text": cleaned})
        full_text_list.append(cleaned)

    full_text = "\n\n".join(full_text_list)
    word_count = len(full_text.split())

    metadata = {
        "title": reader.metadata.title if reader.metadata and reader.metadata.title else path.stem,
        "author": reader.metadata.author if reader.metadata and reader.metadata.author else "Unknown",
        "num_pages": len(reader.pages),
        "word_count": word_count,
        "filename": path.name,
        "filepath": str(path)
    }

    doc_data = {
        "id": path.stem,
        "metadata": metadata,
        "pages": pages,
        "full_text": full_text
    }

    PDF_CACHE[path.stem] = doc_data
    return doc_data

def get_cached_pdf(doc_id: str) -> Optional[Dict[str, Any]]:
    return PDF_CACHE.get(doc_id)

def call_gemini_for_pdf(prompt: str) -> Optional[str]:
    api_key = get_setting("gemini_api_key", GEMINI_API_KEY)
    if not api_key or len(api_key) < 15 or " " in api_key:
        return None
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3}
    }
    models_to_try = [get_setting("gemini_model", GEMINI_MODEL)] + [m for m in FALLBACK_MODELS if m != GEMINI_MODEL]
    for m in models_to_try:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={api_key}"
            res = requests.post(url, json=payload, timeout=25)
            if res.status_code == 200:
                data = res.json()
                return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            continue
    return None

def summarize_pdf_content(doc_id: str) -> Dict[str, Any]:
    doc = get_cached_pdf(doc_id)
    if not doc:
        return {"success": False, "message": "Document not found in cache. Please re-upload."}

    text_preview = doc["full_text"][:15000] # Cap context for token safety
    
    prompt = f"""
You are J.A.R.V.I.S., analyzing a technical document titled '{doc['metadata']['title']}'.
Generate a comprehensive, executive-level summary of this document.

Format your response in sleek markdown with:
1. **Executive Overview**: High-level thesis of the document.
2. **Core Pillars & Themes**: Key topics discussed.
3. **Critical Findings & Data**: Quantifiable facts, statistics, or conclusions.
4. **Actionable Takeaways**: Practical next steps or conclusions.

Document Text:
{text_preview}
"""
    ai_summary = call_gemini_for_pdf(prompt)
    if ai_summary:
        return {
            "success": True,
            "source": "Gemini AI",
            "summary": ai_summary,
            "metadata": doc["metadata"]
        }

    # Offline Fallback Summary Engine
    # Extractive summarization: pick top informative sentences
    sentences = re.split(r"(?<=[.!?])\s+", doc["full_text"])
    key_sentences = [s.strip() for s in sentences if len(s.split()) > 7 and len(s.split()) < 35]
    selected = key_sentences[:6] if len(key_sentences) >= 6 else key_sentences

    fallback_summary = f"""### Executive Overview
Document **{doc['metadata']['filename']}** comprises **{doc['metadata']['num_pages']} pages** and approximately **{doc['metadata']['word_count']} words**.

### Primary Observations:
""" + "\n".join(f"- {s}" for s in selected) + f"""

### Document Metrics:
- **Total Word Count**: {doc['metadata']['word_count']}
- **Page Length**: {doc['metadata']['num_pages']}
- **Identified Title**: {doc['metadata']['title']}
"""
    return {
        "success": True,
        "source": "J.A.R.V.I.S. Local Extraction Engine",
        "summary": fallback_summary,
        "metadata": doc["metadata"]
    }

def ask_pdf_question(doc_id: str, question: str) -> Dict[str, Any]:
    doc = get_cached_pdf(doc_id)
    if not doc:
        return {"success": False, "message": "Document not found. Please upload first."}

    q_lower = question.lower()
    keywords = [w for w in re.findall(r"\w+", q_lower) if len(w) > 3]

    # Find relevant pages
    scored_pages = []
    for p in doc["pages"]:
        score = sum(p["text"].lower().count(k) for k in keywords)
        scored_pages.append((score, p["page"], p["text"]))

    scored_pages.sort(key=lambda x: x[0], reverse=True)
    top_contexts = scored_pages[:3]
    context_text = "\n\n".join(f"[Page {p_num}]: {txt[:2000]}" for _, p_num, txt in top_contexts)
    cited_pages = [p_num for score, p_num, _ in top_contexts if score > 0]
    if not cited_pages:
        cited_pages = [1]

    prompt = f"""
You are J.A.R.V.I.S. Answer the user's question precisely based ONLY on the provided document excerpts.
Cite the relevant page numbers in your answer.

Document excerpts:
{context_text}

User Question: {question}
"""
    ai_answer = call_gemini_for_pdf(prompt)
    if ai_answer:
        return {
            "success": True,
            "answer": ai_answer,
            "cited_pages": cited_pages,
            "source": "Gemini AI"
        }

    # Fallback answer extraction
    if top_contexts and top_contexts[0][0] > 0:
        ans = f"Based on analysis of Page {top_contexts[0][1]}, here is the relevant excerpt addressing your query:\n\n\"{top_contexts[0][2][:400]}...\""
    else:
        ans = f"I scanned the document but could not locate specific occurrences matching your query. Here is an overview from Page 1:\n\n\"{doc['pages'][0]['text'][:300]}...\""

    return {
        "success": True,
        "answer": ans,
        "cited_pages": cited_pages,
        "source": "J.A.R.V.I.S. Extractive Engine"
    }

def extract_pdf_points(doc_id: str) -> Dict[str, Any]:
    doc = get_cached_pdf(doc_id)
    if not doc:
        return {"success": False, "message": "Document not found in cache."}

    prompt = f"""
You are J.A.R.V.I.S. Extract all critical, high-impact bullet points from this document.
Categorize into:
1. Key Facts & Findings
2. Important Metrics & Numbers
3. Recommendations & Conclusions

Document Text:
{doc['full_text'][:12000]}
"""
    ai_points = call_gemini_for_pdf(prompt)
    if ai_points:
        return {"success": True, "points": ai_points, "source": "Gemini AI"}

    # Local extraction
    lines = [l.strip() for l in doc["full_text"].splitlines() if len(l.strip()) > 30]
    sample = lines[:8] if len(lines) >= 8 else lines
    points = "### Key Extracted Points\n" + "\n".join(f"- {pt}" for pt in sample)
    return {"success": True, "points": points, "source": "Local Heuristics"}

def generate_pdf_notes(doc_id: str) -> Dict[str, Any]:
    doc = get_cached_pdf(doc_id)
    if not doc:
        return {"success": False, "message": "Document not found in cache."}

    prompt = f"""
You are J.A.R.V.I.S. Convert this document into clear, elegant study and revision notes.
Include:
- 📌 Core Concepts & Definitions
- 💡 Key Takeaways (Easy to memorize)
- ❓ Quick Self-Test Questions with Answers

Document Text:
{doc['full_text'][:12000]}
"""
    ai_notes = call_gemini_for_pdf(prompt)
    if ai_notes:
        return {"success": True, "notes": ai_notes, "source": "Gemini AI"}

    notes = f"""### J.A.R.V.I.S. Structured Revision Notes
**Document**: {doc['metadata']['title']}
**Pages**: {doc['metadata']['num_pages']}

#### 📌 Overview
These notes synthesize the essential principles presented in '{doc['metadata']['title']}'.

#### 💡 Primary Points
- Review of fundamental objectives and problem statement.
- Analysis of methodologies and experimental/operational framework.
- Core conclusions derived across {doc['metadata']['num_pages']} pages.

*(Connect your Gemini API Key in Settings for deep semantic flashcards and auto-generated Q&A quizzes!)*
"""
    return {"success": True, "notes": notes, "source": "Local Template"}
