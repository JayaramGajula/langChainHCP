# Backend — FastAPI + LangGraph + Groq

The Python backend serves a REST API for HCP/interaction CRUD plus a `/chat` endpoint
that invokes the LangGraph ReAct agent.

> See the top-level [`README.md`](../README.md) for the project overview.

---

## Stack

- **Python 3.10–3.13** (tested on 3.13)
- **FastAPI** + **uvicorn**
- **SQLAlchemy 2** (typed ORM)
- **psycopg 3** (PostgreSQL driver — prebuilt wheels for Python 3.13)
- **LangGraph** (`create_react_agent`) + **`langchain-groq`**
- **Groq** LLM — `llama-3.3-70b-versatile` (was meant to be `gemma2-9b-it`, but Groq decommissioned it; see top-level README)

---

## Setup (Windows PowerShell)

```powershell
cd D:\langChain\backend

# 1. virtualenv
python -m venv .venv
.venv\Scripts\activate

# 2. dependencies
pip install -r requirements.txt

# 3. environment file
copy .env.example .env
# Then edit .env and set GROQ_API_KEY and DATABASE_URL (see below)

# 4. run
uvicorn app.main:app --reload --port 8090
```

On macOS / Linux, replace `.venv\Scripts\activate` with `source .venv/bin/activate`.

The first boot creates tables (`hcps`, `interactions`) and seeds 5 sample doctors via the lifespan hook in `app/main.py`.

---

## Environment variables (`.env`)

```ini
# Get a key at https://console.groq.com
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Model id — change here if Groq adds/removes models
GROQ_MODEL=llama-3.3-70b-versatile

# Postgres URL — special chars in password MUST be URL-encoded
# '@' → %40   ':' → %3A   '/' → %2F   '#' → %23
DATABASE_URL=postgresql+psycopg://postgres:YOUR_URL_ENCODED_PASSWORD@localhost:5432/hcp_crm
```

> **Encoding example:** if your Postgres password is `Jayaram1@3`, the `@` becomes `%403` (the `@` → `%40`, then the literal `3`):
> `postgresql+psycopg://postgres:Jayaram1%403@localhost:5432/hcp_crm`

`.env` is gitignored. Never commit it.

---

## Database setup (Postgres)

```powershell
# Pick the psql.exe matching your Postgres install
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -c "CREATE DATABASE hcp_crm;"
```

Or in pgAdmin: right-click *Databases* → *Create* → *Database* → name = `hcp_crm`.

Tables are created automatically on first uvicorn boot — no migrations required.

---

## API reference

### Health

| Method | Path | Returns |
|---|---|---|
| GET | `/` | `{"service": "hcp-crm", "ok": true}` |

### Interactions (REST)

| Method | Path | Body / Notes |
|---|---|---|
| GET | `/interactions/hcps` | List all HCPs |
| GET | `/interactions` | List all interactions, newest first |
| POST | `/interactions` | `InteractionCreate` body |
| PATCH | `/interactions/{id}` | `InteractionUpdate` partial body |
| DELETE | `/interactions/{id}` | – |

### Chat (LangGraph agent)

| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/chat` | `{"message": "...", "thread_id": "main"}` | `{reply, tool_calls, extracted, suggestions}` |

The `extracted` field is populated when the agent calls `log_interaction` or `edit_interaction` — this is what the frontend uses to prefill the form. The `suggestions` field is populated when `suggest_follow_ups` runs.

Interactive docs at <http://localhost:8090/docs>.

---

## LangGraph agent — internals

```
backend/app/agent/
├── graph.py     get_agent() — singleton ReAct agent
├── tools.py     5 @tool functions
└── prompts.py   SYSTEM_PROMPT + EXTRACTION_PROMPT
```

### How it's built

```python
# graph.py
from langgraph.prebuilt import create_react_agent
from langchain_groq import ChatGroq

model = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.0)
agent = create_react_agent(
    model=model,
    tools=ALL_TOOLS,                 # the 5 tools
    state_modifier=SYSTEM_PROMPT,    # langgraph 0.2.x param name
)
```

### How `log_interaction` works (the heart of the demo)

1. Receives the rep's free text (`raw_text`).
2. Calls Groq with `EXTRACTION_PROMPT` — a strict JSON-only prompt with today's date inlined for relative-date resolution ("yesterday", "last Monday").
3. Parses the JSON response (with a fenced-code-block fallback regex).
4. Resolves the HCP: substring match → token-overlap match → create new HCP.
5. Inserts an `Interaction` row.
6. Returns `{ok, interaction_id, hcp, extracted}` — the `extracted` payload is what the frontend dispatches into the Redux form slice.

### Why type-hints accept `Union[int, str]` on some tools

Llama 3.3 occasionally passes integer arguments as strings (`"1"` instead of `1`). The tools coerce:

```python
@tool
def edit_interaction(interaction_id: Union[int, str], ...):
    interaction_id = int(interaction_id)  # tolerate string ids
    ...
```

---

## Project structure

```
backend/
├── README.md
├── requirements.txt
├── .env.example
├── .env                     ← gitignored — your secrets
└── app/
    ├── __init__.py
    ├── main.py              FastAPI + CORS + lifespan
    ├── db.py                SQLAlchemy engine, sessionmaker, Base
    ├── models.py            HCP, Interaction (SQLAlchemy ORM)
    ├── schemas.py           Pydantic v2 request/response schemas
    ├── seed.py              Seeds 5 sample HCPs
    ├── routes/
    │   ├── __init__.py
    │   ├── interactions.py  REST CRUD endpoints
    │   └── chat.py          /chat endpoint — invokes the agent
    └── agent/
        ├── __init__.py
        ├── graph.py         get_agent() — lazy ReAct agent
        ├── tools.py         5 @tool functions + helpers
        └── prompts.py       System + extraction prompts
```

---

## Common gotchas

| Issue | Cause / Fix |
|---|---|
| `pip install` fails on `psycopg2-binary` (Python 3.13) | We use `psycopg[binary]==3.2.3` instead — already in `requirements.txt`. |
| Connection string ignored | `python-dotenv` is set to `override=True` in `db.py`, so `.env` always wins. Restart uvicorn after editing `.env` (it watches `.py` files only). |
| "Address already in use" | Find the holding process: `Get-NetTCPConnection -LocalPort 8090` then `Stop-Process -Id <PID>`. Or pick a different port and update `frontend/vite.config.ts` proxy. |
| Pydantic complains about `time` field | Fixed — we alias the import (`from datetime import time as time_t`) to avoid shadowing. |
| `model_decommissioned` | Groq retired `gemma2-9b-it`. We use `llama-3.3-70b-versatile`. |
| `tool_use_failed` | Llama sometimes emits malformed tool syntax on chained prompts. The `/chat` route catches this and returns a friendly 200 with a "split into two turns" hint. |
