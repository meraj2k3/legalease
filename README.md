# LegalEase — AI Legal Document Analyzer

Full-stack AI-powered legal document analyzer built with **FastAPI + SQLAlchemy + ChromaDB** (backend) and **Next.js 16 + Tailwind CSS v4 + shadcn/ui + Zustand** (frontend).

## Features

- **Document Ingestion & Indexing**: Upload `.pdf`, `.docx`, `.txt`, or `.md` agreements (up to 25 MB), or launch immediately with built-in sample contracts.
- **Automated Risk Scoring & Clause Audit**: Scores overall contract risk (`0–100`), flags high/critical exposures (uncapped liability, asymmetric indemnity, auto-renewal traps, restrictive covenants), extracts obligations, parties, dates, and missing protections.
- **Plain-English Clause Breakdown**: Filterable clause explorer with original excerpts, page jump links, plain-English explanations, and negotiation tips.
- **Cited RAG Q&A Chat**: Ask questions about any uploaded agreement and receive grounded answers with clickable page citations.
- **Multi-Format Export**: Download audit reports as Markdown (`.md`), Word (`.docx`), printable HTML (`.html`), or JSON (`.json`).
- **Zero-Friction Engine**: Runs out-of-the-box via the built-in Local Legal Engine, and seamlessly upgrades to **Google Gemini** (`GEMINI_API_KEY` in `backend/.env`), **OpenAI**, or **Anthropic Claude** when configured.

## Running the Application

### 1. Start the Backend (FastAPI on port 8000)

```powershell
cd backend
uvicorn main:app --reload --port 8000
```

Copy `backend/.env.example` to `backend/.env` and add your Gemini API key from Google AI Studio whenever you want Gemini-powered analysis and chat. The application also supports OpenAI and Anthropic keys in the same file.

### 2. Start the Frontend (Next.js on port 3000)

In a second terminal:

```powershell
cd frontend
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Next.js automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.
