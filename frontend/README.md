# Frontend — React + Redux + Vite + Tailwind

The two-pane "Log HCP Interaction" screen. Left pane is a structured form (read-only,
mirrors the AI's understanding). Right pane is an AI Assistant chat that drives all
mutations through the LangGraph agent.

> See the top-level [`README.md`](../README.md) for the project overview.

---

## Stack

- **React 18** + **TypeScript**
- **Vite 5** (dev server with HMR)
- **Redux Toolkit** + **react-redux** (state management — required by brief)
- **Tailwind CSS 3** (styling)
- **Google Inter** font (loaded in `index.html`, brief requirement)

No external UI library — everything is hand-built Tailwind to match the mockup.

---

## Setup

```powershell
cd D:\langChain\frontend
npm install
npm run dev
```

Open <http://localhost:5173>.

The dev server proxies `/interactions` and `/chat` to `http://localhost:8090` (the FastAPI backend) — see `vite.config.ts`. **Make sure the backend is running first.**

If your backend runs on a different port, edit:

```ts
// vite.config.ts
proxy: {
  "/interactions": "http://localhost:<your-port>",
  "/chat": "http://localhost:<your-port>",
}
```

---

## Environment

The frontend has **no env vars** — it always talks to the backend via the Vite proxy in dev. For production you would build with `npm run build` and serve the backend on the same origin (or set up a reverse proxy).

---

## Project structure

```
frontend/
├── README.md
├── package.json
├── vite.config.ts             dev proxy → :8090
├── tsconfig.json
├── tailwind.config.js
├── postcss.config.js
├── index.html                 loads Google Inter
└── src/
    ├── main.tsx               React entrypoint, wraps App in <Provider>
    ├── store.ts               configureStore with 2 slices
    ├── App.tsx                Two-pane layout (form | chat)
    ├── index.css              Tailwind directives + Inter font-family
    ├── features/
    │   ├── interaction/
    │   │   └── interactionSlice.ts   form state + prefillFromAI action
    │   └── chat/
    │       └── chatSlice.ts          message log
    └── components/
        ├── LogInteractionForm.tsx    Read-only structured form
        └── AIAssistant.tsx           Chat panel
```

---

## How the form auto-fills

1. User types a message and clicks `⚡ Log` in `AIAssistant.tsx`.
2. `POST /chat` returns `{reply, tool_calls, extracted, suggestions}`.
3. If `extracted` is present (came from `log_interaction` or `edit_interaction`), the component dispatches `prefillFromAI(extracted)` into `interactionSlice`.
4. `LogInteractionForm` re-renders from Redux state — every field updates.
5. If `suggestions` is present (came from `suggest_follow_ups`), the blue "AI Suggested Follow-ups" list populates.

The form is **read-only** by design (`readOnly` on inputs, `disabled` on selects/radios) — the only way to mutate it is through the chat. This is intentional: the screen is "AI-managed" so every change is captured through natural language and validated by the LLM.

---

## Redux state shape

```ts
{
  interaction: {
    hcp_id: number | null,
    hcp_name: string,
    type: "Meeting" | "Call" | "Email" | "Visit" | "Conference",
    date: string,                      // ISO yyyy-mm-dd
    time: string,                      // hh:mm
    attendees: string,
    topics: string,
    materials: string,
    samples: string,
    sentiment: "Positive" | "Neutral" | "Negative",
    outcomes: string,
    follow_ups: string,
    ai_suggestions: string[],          // from suggest_follow_ups tool
    last_saved_id: number | null,
  },
  chat: {
    messages: { role: "user" | "assistant", content: string, tool_calls?: [...] }[],
    input: string,
    loading: boolean,
  }
}
```

---

## UI elements (matches the mockup screenshot)

- **HCP Name** — autocompleted via `/interactions/hcps`
- **Interaction Type** — dropdown: Meeting, Call, Email, Visit, Conference
- **Date / Time** — locked
- **Attendees**, **Topics Discussed** — locked text
- **🎙 Summarize from Voice Note** — button is present, disabled (cosmetic — would integrate Web Speech API)
- **Materials Shared / Samples Distributed** — populated via the AI extraction
- **Observed/Inferred HCP Sentiment** — radio (locked) — set by the AI from rep's text
- **Outcomes**, **Follow-up Actions** — locked text
- **AI Suggested Follow-ups** — blue list, populated only after `suggest_follow_ups` runs
- **Clear Form** — only writable button, resets the slice

---

## Build for production

```powershell
npm run build
```

Outputs to `dist/`. Serve with any static host or have FastAPI mount it on `/`.
