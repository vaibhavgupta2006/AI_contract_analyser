[README.md](https://github.com/user-attachments/files/24938620/README.md)
# AI Legal Sentinel for India (FastAPI + Ollama)

Privacy-first, India-law-grounded contract analyzer that flags predatory clauses and explains them in simple terms (ELI5).  
Built for hackathons and local demos using **Ollama** (local LLM) + a **deterministic rule engine**.

## Features
- ✅ Upload **PDF** contracts and analyze them in-memory (no database)
- ✅ India-law grounded prompts (Indian Contract Act, 1872 etc.)
- ✅ **Rule engine first**, LLM fallback (better explainability + stability)
- ✅ Clause-wise analysis + ELI5 explanation
- ✅ Overall risk score (0–100)
- ✅ Swagger UI for testing (`/docs`)

---

## Project Structure
```
ai-legal-sentinel/
│
├── main.py            # FastAPI backend
├── rule_engine.py     # deterministic rules
├── requirements.txt
└── README.md
```

---

## Requirements (Laptop)
### Minimum (recommended for smooth demo)
- **Windows 10/11**
- **Python 3.10 – 3.12** (Python 3.13 usually works but some libs can be less stable)
- **RAM:** 8 GB (16 GB recommended)
- **Storage:** 5–10 GB free (models + cache)
- **GPU:** Optional (NVIDIA helps). CPU also works but slower.
- **Ollama installed** (local LLM server)

---

## Step-by-step Setup (Windows + VS Code)

### 1) Install Ollama
Download and install Ollama from the official site:
- https://ollama.com

Verify:
```powershell
ollama --version
```

### 2) Pull the model (one-time)
```powershell
ollama pull llama3
```

### 3) Start the Ollama server
Keep this terminal open:
```powershell
ollama serve
```
> If you get “port already in use”, Ollama is already running — that’s okay.

---

## Backend Setup

### Option A (Recommended): Use a virtual environment
From your project folder:
```powershell
python -m venv venv
.\venv\Scripts\activate
```

### Option B: No virtual environment
You can skip venv and install packages globally (not recommended long-term).

### Install dependencies
```powershell
pip install -r requirements.txt
```

---

## Run the Backend
In a **new terminal** (leave `ollama serve` running):
```powershell
.\venv\Scripts\activate   # if using venv
uvicorn main:app --reload
```

Open:
- Backend health: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/docs`

---

## API Endpoints
### Health Check
- `GET /`
Returns:
```json
{"status":"AI Legal Sentinel backend running"}
```

### Analyze Text
- `POST /analyze-text`
Body:
```json
{"text":"...contract text..."}
```

### Analyze File (PDF)
- `POST /analyze-file`
Form-data: `file = <pdf>`

---

## Quick Test Text (paste into `/docs` → POST `/analyze-text`)
```json
{
  "text": "The freelancer shall not work with any other client for two years after termination. Any breach will result in a penalty of INR 500000 payable immediately."
}
```

---

## PDF Testing
Use `/docs` → **POST** `/analyze-file` and upload a contract PDF.

---

## Frontend Integration (short)
Your frontend should call these endpoints:
- `POST http://127.0.0.1:8000/analyze-text` (JSON)
- `POST http://127.0.0.1:8000/analyze-file` (multipart/form-data)

Example (file upload JS):
```js
const form = new FormData();
form.append("file", fileInput.files[0]);

const res = await fetch("http://127.0.0.1:8000/analyze-file", {
  method: "POST",
  body: form
});
const data = await res.json();
```

---

## Troubleshooting

### 1) 500 Internal Server Error
Check the **uvicorn terminal** traceback. Common causes:
- Ollama not running → start `ollama serve`
- Model missing → `ollama pull llama3`
- NLTK missing resources → see below

### 2) NLTK error: punkt_tab not found
Run:
```powershell
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab')"
```

### 3) Upload error: python-multipart missing
Install:
```powershell
pip install python-multipart
```

### 4) Ollama “port already in use”
Ollama is already running. Confirm:
```powershell
ollama list
```

---

## Notes (Hackathon)
- No database needed: analysis is done **in-memory**
- Privacy-first: no contract is stored
- Deterministic rule engine improves explainability and avoids hallucinations

---

## License
Hackathon/demo use. Add your preferred license if submitting as open source.
