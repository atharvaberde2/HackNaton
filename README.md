# SourceChain

Two endpoints:
- `POST /plan` — turn a scientific hypothesis into a runnable experiment plan
  (parsed hypothesis + literature QC + protocol + materials + budget + timeline + validation)
- `POST /analyze` — legacy adversarial fact-checker (claim → SUPPORTED/REFUTED/UNCERTAIN)

# How to run frontend:
cd frontend
npm run dev

# How to run backend:
cd backend
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Required env vars (.env):
OPENAI_API_KEY=your_openai_api_key
MODEL_NAME=gpt-4o-mini
EMBEDDING_MODEL=text-embedding-3-small
HUGGINGFACE_TOKEN=your_huggingface_token

# Try /plan
curl -X POST http://127.0.0.1:8000/plan \
  -H "Content-Type: application/json" \
  -d '{"hypothesis": "Replacing sucrose with trehalose as a cryoprotectant in HeLa cell freezing medium will increase post-thaw viability by at least 15 percentage points compared to standard DMSO protocol."}'
