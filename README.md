# AI Interviewer

A semester-project platform: JWT authentication, AI-powered chat &amp; video mock
interviews, a resume generator, and a resume analyzer — with a token/credit
system gating the AI features.

**Everything here is free and open-source.** No paid AI API, no paid database,
no paid document-generation service, and no paid speech-to-text service is
required to run this end to end.

## How it stays 100% free

| Feature | What it uses | Why it's free |
|---|---|---|
| Auth / JWT | `python-jose`, `bcrypt` | Open-source PyPI packages |
| Database | SQLite (a file) | Ships with Python, no server/hosting needed |
| Interview questions & scoring | Local template bank + rule-based heuristics (`app/ai/question_bank.py`) | Runs entirely on your machine, no API calls |
| Video transcription | Browser's built-in **Web Speech API** (Chrome/Edge) | Built into the browser, no key, no cost |
| Resume parsing | `pdfplumber`, `python-docx` | Open-source |
| Resume PDF generation | `reportlab` | Open-source |
| Resume-vs-job-description matching | `scikit-learn` TF-IDF + cosine similarity | Runs locally, no API |
| Optional smarter AI | [Ollama](https://ollama.com) (optional, off by default) | Free, open-source, runs 100% on your own machine |

If you ever want noticeably smarter interview questions and feedback, install
[Ollama](https://ollama.com) locally, pull a free model (`ollama pull llama3.2`),
run `ollama serve`, then set `OLLAMA_ENABLED=true` in `backend/.env`. The app
works fully offline without this step — it's purely an optional upgrade.

## Project structure

```
ai-interviewer/
├── backend/                 FastAPI app
│   ├── app/
│   │   ├── main.py          App entrypoint, CORS, router wiring
│   │   ├── config.py        Reads .env
│   │   ├── database.py      SQLite/SQLAlchemy setup
│   │   ├── models.py        User, Resume, Interview, TokenTransaction, etc.
│   │   ├── schemas.py       Pydantic request/response models
│   │   ├── security.py      JWT + bcrypt password hashing
│   │   ├── dependencies.py  get_current_user, deduct_tokens
│   │   ├── routers/
│   │   │   ├── auth.py      signup / login / refresh / logout / me
│   │   │   ├── tokens.py    balance / history / refill
│   │   │   ├── resume.py    upload / analyze / generate / download
│   │   │   └── interview.py start / answer / list (chat + video)
│   │   ├── ai/
│   │   │   ├── question_bank.py  role-based questions + answer scoring
│   │   │   ├── llm_client.py     optional local Ollama integration
│   │   │   └── analyzer.py       TF-IDF resume-vs-JD matching
│   │   └── utils/
│   │       ├── resume_parser.py  PDF/DOCX/TXT text extraction
│   │       └── pdf_generator.py  ReportLab resume PDF builder
│   ├── requirements.txt
│   └── .env.example
└── frontend/                 Plain HTML/CSS/JS (no build step, no npm needed)
    ├── index.html             Landing page
    ├── css/style.css
    ├── js/api.js               Shared fetch()-based API client + JWT handling
    └── pages/
        ├── signup.html
        ├── login.html
        ├── dashboard.html
        ├── chat-interview.html
        ├── video-interview.html
        ├── resume-analyzer.html
        └── resume-generator.html
```

## Running the backend

Requires Python 3.10+.

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env            # edit SECRET_KEY before any real deployment

uvicorn app.main:app --reload --port 8000
```

The API will be live at `http://127.0.0.1:8000`, with interactive docs at
`http://127.0.0.1:8000/docs`. On first run it creates `ai_interviewer.db`
(a SQLite file) automatically — no database server to install.

## Running the frontend

No build step, no npm install. Just serve the `frontend/` folder as static
files (opening `index.html` directly with `file://` will hit CORS issues
with the browser APIs used, so use a tiny local server instead):

```bash
cd frontend
python -m http.server 5500
```

Then open `http://127.0.0.1:5500` in **Chrome or Edge** (required for the
free Web Speech API used by the video interview page — other browsers will
still work for every other feature, just without live video transcription).

`frontend/js/api.js` points at `http://127.0.0.1:8000` by default — change
`API_BASE` at the top of that file if you run the backend on a different
host/port.

## How the token system works

- New signups start with 50 free tokens (`SIGNUP_FREE_TOKENS` in `.env`).
- Costs: chat/video interview = 2 tokens per question (10 for a full 5-question
  session), resume analysis = 5 tokens, resume generation = 5 tokens.
- Every deduction is recorded in `token_transactions` so you always have an
  auditable balance history (`GET /tokens/history`).
- A `/tokens/refill` demo endpoint adds 20 tokens — swap this out for real
  logic (daily free refill, admin grant, etc.) as needed; there's no payment
  gateway wired in since the goal was a fully free stack.

## Notes on the video interview

Video is captured in-browser with `MediaRecorder` purely so the candidate can
see themselves while answering — it is **not uploaded** to the backend.
Speech-to-text happens live in the browser via the Web Speech API, and only
the resulting **text transcript** is sent to the server, where it's scored
with the exact same free heuristic/AI pipeline as the chat interview. This
keeps the whole video feature free and avoids needing any paid transcription
API or heavy local speech model.

## Extending this project

- Swap SQLite for Postgres by changing `DATABASE_URL` in `.env` (SQLAlchemy
  already supports both — just `pip install psycopg2-binary`).
- Add Google OAuth via Supabase Auth if you want social login without
  building it from scratch.
- The `deduct_tokens()` helper in `dependencies.py` is the single place to
  change how token costs are calculated if you want dynamic pricing.
