# AI-First CRM — HCP Log Interaction Module

An AI-first Customer Relationship Management module for life-science field reps to log
Healthcare Professional (HCP) interactions through a **conversational chat** backed by a
LangGraph agent. The structured form on the left mirrors the AI's understanding of the
conversation in real time and is updated **only** through chat (read-only by design).

> 📁 Folder-specific guides: [`backend/README.md`](./backend/README.md) and [`frontend/README.md`](./frontend/README.md)

---

## Tech stack

| Layer | Tech |
|---|---|
| Frontend | React 18 + TypeScript + Vite, Redux Toolkit, Tailwind CSS, Google **Inter** |
| Backend | Python 3.13, FastAPI, SQLAlchemy 2 |
| AI Agent | **LangGraph** (`create_react_agent`) + `langchain-groq` |
| LLM | Groq **`llama-3.3-70b-versatile`** — see *Why not gemma2-9b-it?* below |
| DB | **PostgreSQL** (psycopg3 driver) |

---

## ❓ Why aren't we using `gemma2-9b-it`?

The task brief mandated `gemma2-9b-it`. We initially used it. **However, Groq has decommissioned that model.** Calling it now returns:

```json
{
  "error": {
    "message": "The model `gemma2-9b-it` has been decommissioned and is no longer supported.",
    "type": "invalid_request_error",
    "code": "model_decommissioned"
  }
}
```

**What we did:**

- Switched to `llama-3.3-70b-versatile`, which the brief itself listed as an acceptable alternative ("you may also consider llama-3.3-70b-versatile for context").
- The model id is **a single env var**: `GROQ_MODEL` in `backend/.env`. If Groq ships a Gemma successor (or you have access to a different model), change one line — no code edits needed.
- See <https://console.groq.com/docs/deprecations> for the official deprecation list.

---

## LangGraph agent — role & tools

The LangGraph agent acts as a **sales-rep co-pilot**. It receives free-text notes from the rep, decides which tools to call, persists structured data, and pushes the structured payload back to the UI so the form fills in live.

It runs as a **ReAct agent** (`langgraph.prebuilt.create_react_agent`) — a tool-calling loop where the LLM iteratively decides which tool to invoke until it has enough information to answer.

### The 5 tools (all in `backend/app/agent/tools.py`)

| # | Tool | Purpose |
|---|---|---|
| 1 | **`log_interaction`** *(mandatory)* | Takes the rep's raw text, uses the LLM to extract `{hcp_name, type, date, topics, sentiment, outcomes, follow_ups, materials, samples}` as JSON, fuzzy-matches or creates the HCP, persists an `Interaction` row, and returns the structured payload so the UI can prefill the form. |
| 2 | **`edit_interaction`** *(mandatory)* | Updates fields on an existing interaction by id (sentiment, topics, outcomes, follow_ups, type). Returns the full updated record so the form reflects the change. |
| 3 | **`search_hcp`** | Case-insensitive `LIKE` lookup of HCPs by name fragment. |
| 4 | **`suggest_follow_ups`** | Uses the LLM to generate 3 strategic next-step actions from an interaction's topics. Populates the blue *AI Suggested Follow-ups* list in the UI. |
| 5 | **`get_hcp_history`** | Returns the most recent N interactions for an HCP (rep context). |

---

## Quick start (full project)

### Prerequisites

- **Python 3.10–3.13** (tested on 3.13)
- **Node.js 18+**
- **PostgreSQL 14+** running locally on `localhost:5432`
- **Groq API key** — free at <https://console.groq.com>

### 1. Database

In `psql` (or pgAdmin):
```sql
CREATE DATABASE hcp_crm;
```

### 2. Backend

```powershell
cd D:\langChain\backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env       # then edit .env: set GROQ_API_KEY and DATABASE_URL
uvicorn app.main:app --reload --port 8090
```

On first boot, the lifespan hook auto-creates the `hcps` and `interactions` tables and seeds 5 sample doctors.

### 3. Frontend

In a new terminal:
```powershell
cd D:\langChain\frontend
npm install
npm run dev
```

Open <http://localhost:5173>.

---

## How to test (5 minutes — exercises all 5 tools)

Paste these in the chat panel **one at a time**:

```
1. Met Dr. Anjali Sharma yesterday at Apollo, discussed OncoBoost Phase III efficacy, positive sentiment, shared brochure, follow up in 2 weeks
2. Change sentiment to Negative on interaction 1
3. Find HCPs named Patel
4. Suggest follow-ups for interaction 1
5. Show me Dr. Sharma's last 3 interactions
```

Watch the `🔧 Tools used:` line in each chat reply to confirm which tool fired.

---

## Project layout

```
langChain/
├── README.md                 ← this file
├── .gitignore
├── image.png                 ← UI mockup reference
├── backend/
│   ├── README.md             ← backend-specific setup + API reference
│   ├── requirements.txt
│   ├── .env.example
│   └── app/
│       ├── main.py           FastAPI entrypoint, CORS, lifespan
│       ├── db.py             SQLAlchemy engine + session
│       ├── models.py         HCP, Interaction
│       ├── schemas.py        Pydantic request/response
│       ├── seed.py           Seeds 5 sample HCPs on first boot
│       ├── routes/
│       │   ├── interactions.py   REST CRUD
│       │   └── chat.py           POST /chat → LangGraph agent
│       └── agent/
│           ├── graph.py      build_agent() with create_react_agent
│           ├── tools.py      The 5 @tool functions
│           └── prompts.py    System prompt + extraction prompt
└── frontend/
    ├── README.md             ← frontend-specific setup
    ├── package.json
    ├── vite.config.ts        proxies /interactions and /chat to :8090
    ├── tailwind.config.js
    ├── index.html            loads Inter from Google Fonts
    └── src/
        ├── main.tsx
        ├── store.ts          Redux store
        ├── App.tsx           Two-pane layout
        ├── features/
        │   ├── interaction/  interactionSlice (form state)
        │   └── chat/         chatSlice (message log)
        └── components/
            ├── LogInteractionForm.tsx   Read-only structured form
            └── AIAssistant.tsx          Chat panel
```

---

## Architecture flow

```
┌────────────────────┐                        ┌──────────────────────────┐
│  React + Redux UI  │                        │   FastAPI backend         │
│                    │                        │                           │
│  ┌──────────────┐  │  POST /chat            │  ┌────────────────────┐  │
│  │ AIAssistant  │──┼───{message}──────────▶ │  │ /chat route        │  │
│  └──────┬───────┘  │                        │  └────────┬───────────┘  │
│         │          │                        │           │              │
│         ▼          │                        │           ▼              │
│  ┌──────────────┐  │  prefillFromAI         │  ┌────────────────────┐  │
│  │ chatSlice    │  │  ◀─{extracted}─────    │  │ LangGraph agent    │  │
│  └──────┬───────┘  │                        │  │ (create_react_agent)│ │
│         │          │                        │  └────────┬───────────┘  │
│         ▼          │                        │           │              │
│  ┌──────────────┐  │                        │           ▼              │
│  │ interaction  │  │                        │  ┌────────────────────┐  │
│  │   Slice      │  │                        │  │ 5 tools (Python)   │  │
│  └──────┬───────┘  │                        │  │ + Groq LLM         │  │
│         ▼          │                        │  └────────┬───────────┘  │
│  ┌──────────────┐  │                        │           ▼              │
│  │ LogInteract- │  │                        │  ┌────────────────────┐  │
│  │  ionForm     │  │                        │  │ SQLAlchemy ↔ Postgres│ │
│  │ (read-only)  │  │                        │  └────────────────────┘  │
│  └──────────────┘  │                        │                           │
└────────────────────┘                        └──────────────────────────┘
```

The form on the left is **read-only by design** — the only way to mutate it is through the AI Assistant on the right. This enforces an AI-first workflow: every interaction is captured through natural language and validated by the LLM into structured data.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `psycopg2 build failed` on Python 3.13 | Already fixed — we use `psycopg[binary]==3.2.3` (psycopg3) which has prebuilt 3.13 wheels. |
| `model_decommissioned` from Groq | Set `GROQ_MODEL=llama-3.3-70b-versatile` in `backend/.env`. |
| `tool_use_failed` (Llama produces malformed function calls on chained prompts) | Already mitigated: `chat.py` returns a graceful 200 with a "split into two turns" message. Use one tool per prompt for the demo. |
| `password authentication failed` | URL-encode special chars in `DATABASE_URL`: `@` → `%40`, `:` → `%3A`, `/` → `%2F`. |
| Port 8000 / 8090 in use | `Get-NetTCPConnection -LocalPort 8090` to find the PID, then `Stop-Process -Id <PID>`. |
| CORS error in browser | Backend already allows `http://localhost:5173`. Restart uvicorn if you edited `main.py`. |
| Form doesn't auto-fill | Check the `🔧 Tools used:` line — `log_interaction` must have fired. If chat just replied as text, rephrase to be more interaction-like ("Met Dr. X about Y, sentiment Z"). |

---

## Submission checklist

- [x] Single GitHub repo with `frontend/` and `backend/`
- [x] LangGraph mandatory — yes, `create_react_agent` in `backend/app/agent/graph.py`
- [x] Groq LLM — yes (Llama 3.3, since gemma2-9b-it is decommissioned)
- [x] 5 tools — yes, including the two mandatory ones
- [x] Postgres — yes, via psycopg3
- [x] React + Redux frontend — yes
- [x] Google Inter font — yes, loaded in `index.html`

