# YouTube Fact Checker MVP

An AI-powered system that extracts factual claims from YouTube videos, verifies them against authoritative sources, and generates a timestamped fact-check report with confidence scores.

---

## Architecture

```
User → Next.js Frontend → FastAPI Backend → Background Task
                                              ├── TranscriptService   (youtube-transcript-api)
                                              ├── ChunkService        (sliding-window chunker)
                                              ├── ClaimExtractorService (Gemini Pro)
                                              ├── SearchService       (Wikipedia, PubMed, Semantic Scholar, DDG)
                                              ├── VerificationService (Gemini Pro)
                                              ├── ScoringService      (weighted trust score)
                                              └── PostgreSQL
```

---

## Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 14+ (running locally)
- A [Google AI Studio](https://aistudio.google.com/) API key (Gemini Pro)

---

## Quick Start

### 1. PostgreSQL

```bash
# Create the database
psql -U postgres -c "CREATE DATABASE yt_factchecker;"
```

### 2. Backend

```bash
cd backend

# Create and activate virtualenv
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env: set DATABASE_URL and GEMINI_API_KEY

# Start server (tables are created automatically on startup)
uvicorn main:app --reload --port 8000
```

The API is now at `http://localhost:8000`.  
Docs: `http://localhost:8000/docs`

### 3. Frontend

```bash
cd frontend

npm install
npm run dev
```

Open `http://localhost:3000`.

---

## API Reference

### `POST /api/v1/analyze`
```json
{ "url": "https://www.youtube.com/watch?v=..." }
```
Returns: `{ "job_id": "uuid" }`

### `GET /api/v1/status/{job_id}`
Returns: `{ "status": "PENDING|PROCESSING|COMPLETED|FAILED" }`

### `GET /api/v1/results/{job_id}`
Returns the full report with claims, verdicts, confidence scores, and sources.

### `GET /api/v1/claims/{video_id}`
Returns all claims for a video.

### `GET /api/v1/sources/{claim_id}`
Returns evidence sources for a claim.

---

## Verdict Scale

| Verdict | Meaning |
|---|---|
| **True** | Accurately supported by evidence |
| **Partially True** | Broadly correct but incomplete or oversimplified |
| **Misleading** | Technically accurate but creates a false impression |
| **False** | Demonstrably incorrect |
| **Unverifiable** | Insufficient evidence to confirm or deny |

---

## Trust Score

The trust score (0–100) is a confidence-weighted average across all verified claims:

- Each claim contributes proportionally to its verification confidence.
- `True` = 100%, `Partially True` = 60%, `Misleading` = 20%, `False` = 0%, `Unverifiable` = 50% (neutral).

---

## Project Structure

```
yt-factchecker/
├── backend/
│   ├── main.py                        # FastAPI app entry point
│   ├── requirements.txt
│   ├── .env.example
│   ├── app/
│   │   ├── config.py                  # Pydantic settings
│   │   ├── api/
│   │   │   ├── analyze.py             # POST /analyze
│   │   │   ├── status.py              # GET /status/{id}
│   │   │   └── results.py             # GET /results, /claims, /sources
│   │   ├── services/
│   │   │   ├── transcript_service.py  # YouTube transcript extraction
│   │   │   ├── chunk_service.py       # Sliding-window text chunker
│   │   │   ├── claim_extractor.py     # Gemini claim extraction
│   │   │   ├── search_service.py      # Multi-source evidence search
│   │   │   ├── verification_service.py# Gemini claim verification
│   │   │   ├── scoring_service.py     # Trust score computation
│   │   │   └── pipeline_service.py    # Orchestrates full pipeline
│   │   ├── db/
│   │   │   ├── database.py            # SQLAlchemy engine + session
│   │   │   └── models.py              # Video, Claim, Source ORM models
│   │   ├── schemas/
│   │   │   ├── video_schema.py
│   │   │   ├── claim_schema.py
│   │   │   ├── source_schema.py
│   │   │   └── scoring_schema.py
│   │   └── prompts/
│   │       ├── extract_claims.txt     # Gemini extraction prompt
│   │       └── verify_claims.txt      # Gemini verification prompt
│   └── migrations/
│       └── versions/001_initial_schema.py
└── frontend/
    ├── app/
    │   ├── layout.tsx
    │   ├── page.tsx                   # Home: URL input
    │   ├── globals.css
    │   ├── analyze/[id]/page.tsx      # Polling progress page
    │   └── results/[id]/page.tsx      # Full results display
    ├── components/
    │   ├── TrustScore.tsx             # Circular gauge
    │   ├── StatsCard.tsx              # Verdict count grid
    │   ├── Timeline.tsx               # Scrubber with claim dots
    │   ├── ClaimCard.tsx              # Expandable claim row
    │   └── SourceCard.tsx             # Evidence source item
    ├── services/api.ts                # fetch wrappers + helpers
    ├── types/index.ts                 # TypeScript interfaces
    ├── tailwind.config.js
    ├── next.config.js
    └── package.json
```

---

## Design Principles

- **SOLID**: Each service has a single responsibility and is independently testable.
- **No magic frameworks**: No LangChain, no vector DB, no Redis. Just direct API calls.
- **Graceful degradation**: Evidence search failures don't abort the pipeline; claims become `Unverifiable`.
- **Extensible pipeline**: Each stage returns a typed structure; adding a new source or model is a one-file change.

---

## Future Extensions (Phase 2+)

- Podcast / audio file upload (Whisper transcription)
- Bias analysis module
- Speaker credibility scoring
- Contradiction detection across claims
- Browser extension for real-time checking
- Celery + Redis for distributed processing at scale
