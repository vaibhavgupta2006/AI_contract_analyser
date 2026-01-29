# ================================
# AI LEGAL SENTINEL – BACKEND (FIX 1)
# FastAPI + Ollama (Local LLM)
# - Privacy: in-memory (no DB)
# - Indian law grounded
# - Rule engine first, LLM fallback
# - Forces/Parses strict JSON from LLM
# ================================

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import io
import uuid
import json
import re

import ollama
import nltk
from nltk.tokenize import sent_tokenize
import pdfplumber

from rule_engine import apply_rules  # make sure rule_engine.py is in same folder

# -----------------------------
# NLTK downloads (run once; cached)
# -----------------------------
nltk.download("punkt", quiet=True)
nltk.download("punkt_tab", quiet=True)

# -----------------------------
# FastAPI app
# -----------------------------
app = FastAPI(title="AI Legal Sentinel – India")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # for hackathon; restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# Request model (JSON body)
# -----------------------------
class ContractRequest(BaseModel):
    text: str

# -----------------------------
# Indian Law Context + Fair Template
# -----------------------------
INDIAN_LAW_CONTEXT = """
You are a legal expert strictly trained in Indian Law.
Use ONLY Indian statutes.

Relevant laws:
- Section 27, Indian Contract Act, 1872 – Restraint of Trade (non-compete usually void)
- Section 23, Indian Contract Act, 1872 – Unlawful Object or Consideration
- Section 74, Indian Contract Act, 1872 – Penalty clauses must be reasonable
- Copyright Act, 1957 – Author is first owner unless explicitly assigned
- Information Technology Act, 2000 – Data obligations

Do NOT cite US, UK, or foreign laws.
"""

FAIR_TEMPLATE = """
A fair freelance contract generally includes:
- Freedom to work with multiple clients
- Reasonable notice period for termination
- No post-termination non-compete
- IP remains with creator unless clearly assigned
- No excessive financial penalties
"""

# -----------------------------
# Helpers
# -----------------------------
def extract_text_from_pdf(file_bytes: bytes) -> str:
    text = ""
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text


def split_clauses(text: str):
    clauses = sent_tokenize(text)
    return [c.strip() for c in clauses if len(c.strip()) > 40]


def extract_json(s):
    """
    Extract the first JSON object from an LLM response string.
    Handles cases where the model wraps JSON in text/markdown.
    """
    if isinstance(s, dict):
        return s
    if not isinstance(s, str):
        return None
    m = re.search(r"\{[\s\S]*\}", s)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def ask_ollama(prompt: str) -> str:
    """
    Calls Ollama chat. Raises a clean error if Ollama is unavailable.
    """
    try:
        response = ollama.chat(
            model="llama3:latest",  # safer than plain "llama3" on some setups
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0}
        )
        return response["message"]["content"]
    except Exception as e:
        # This prevents silent 500s and helps debugging
        raise HTTPException(status_code=503, detail=f"Ollama failed: {str(e)}")


# -----------------------------
# Core analysis
# -----------------------------
def analyze_clause(clause: str):
    # 1) Rule engine first (deterministic)
    rule_hits = apply_rules(clause)

    if rule_hits:
        hit = rule_hits[0]
        # Your rule engine may return different keys; normalize safely
        risk = hit.get("risk") or hit.get("severity") or "MEDIUM"
        law = hit.get("law", "Indian law")
        reason = hit.get("reason") or hit.get("issue") or hit.get("risk") or "Flagged by rule engine"
        eli5 = hit.get("eli5") or reason

        # Normalize risk to LOW/MEDIUM/HIGH if possible
        risk_upper = str(risk).upper()
        if risk_upper not in ("LOW", "MEDIUM", "HIGH"):
            # If your rule engine uses severity like "High", normalize
            if "HIGH" in risk_upper:
                risk_upper = "HIGH"
            elif "LOW" in risk_upper:
                risk_upper = "LOW"
            else:
                risk_upper = "MEDIUM"

        return {
            "risk": risk_upper,
            "law": law,
            "reason": reason,
            "eli5": eli5
        }

    # 2) LLM fallback (force strict JSON)
    prompt = f"""
{INDIAN_LAW_CONTEXT}

Analyze this clause:
\"\"\"{clause}\"\"\"

Return ONLY valid JSON (no markdown, no backticks, no extra text).

Rules:
- "risk" must be exactly one of: LOW, MEDIUM, HIGH
- "law" must cite Indian Act + Section when possible

JSON format:
{{
  "risk": "LOW|MEDIUM|HIGH",
  "law": "",
  "reason": "",
  "eli5": ""
}}
"""
    raw = ask_ollama(prompt)
    parsed = extract_json(raw)

    if not parsed:
        # fallback if model output isn't parseable
        return {
            "risk": "MEDIUM",
            "law": "",
            "reason": "Could not parse model output into JSON",
            "eli5": "AI response formatting failed; please try again."
        }

    # Ensure required keys exist
    parsed.setdefault("risk", "MEDIUM")
    parsed.setdefault("law", "")
    parsed.setdefault("reason", "")
    parsed.setdefault("eli5", "")

    # Enforce risk normalization
    r = str(parsed["risk"]).upper()
    if r not in ("LOW", "MEDIUM", "HIGH"):
        # heuristic mapping if model slips
        if "HIGH" in r:
            r = "HIGH"
        elif "LOW" in r:
            r = "LOW"
        else:
            r = "MEDIUM"
    parsed["risk"] = r

    return parsed


def deviation_check(clause: str):
    prompt = f"""
Compare the clause with a fair freelance contract.

Fair Contract Standard:
{FAIR_TEMPLATE}

Clause:
\"\"\"{clause}\"\"\"

Return ONLY valid JSON (no markdown, no extra text):

{{
  "harsh": true,
  "reason": ""
}}
"""
    raw = ask_ollama(prompt)
    parsed = extract_json(raw)

    if not parsed:
        return {"harsh": True, "reason": "Could not parse model output into JSON"}

    parsed.setdefault("harsh", True)
    parsed.setdefault("reason", "")
    return parsed


def calculate_risk_score(analyses):
    """
    Score based on standardized risk levels.
    """
    score = 0
    for a in analyses:
        if isinstance(a, str):
            a = extract_json(a) or {}
        if not isinstance(a, dict):
            continue

        risk = str(a.get("risk", "")).upper()

        if "HIGH" in risk:
            score += 25
        elif "MEDIUM" in risk:
            score += 15
        elif "LOW" in risk:
            score += 5
        else:
            # Unknown risk labels fallback
            score += 10

    return min(score, 100)

# -----------------------------
# API Endpoints
# -----------------------------
@app.post("/analyze-text")
async def analyze_text(request: ContractRequest):
    contract_text = request.text

    clauses = split_clauses(contract_text)
    results = []

    for clause in clauses:
        analysis = analyze_clause(clause)
        deviation = deviation_check(clause)

        results.append({
            "id": str(uuid.uuid4()),
            "clause": clause,
            "analysis": analysis,
            "deviation": deviation
        })

    risk_score = calculate_risk_score([r["analysis"] for r in results])

    return {
        "overall_risk_score": risk_score,
        "total_clauses": len(clauses),
        "analysis": results
    }


@app.post("/analyze-file")
async def analyze_file(file: UploadFile = File(...)):
    content = await file.read()

    if file.filename.lower().endswith(".pdf"):
        text = extract_text_from_pdf(content)
    else:
        # optional: add docx support later
        text = content.decode("utf-8", errors="ignore")

    # fully in-memory processing
    return await analyze_text(ContractRequest(text=text))


@app.get("/")
def health_check():
    return {"status": "AI Legal Sentinel backend running"}

# -----------------------------
# Run:
# uvicorn main:app --reload
# -----------------------------
