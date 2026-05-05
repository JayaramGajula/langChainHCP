import { useSelector, useDispatch } from "react-redux";
import { RootState } from "../store";
import { addMessage, setInput, setLoading } from "../features/chat/chatSlice";
import {
  prefillFromAI,
  setSuggestions,
} from "../features/interaction/interactionSlice";

export default function AIAssistant() {
  const { messages, input, loading } = useSelector((s: RootState) => s.chat);
  const dispatch = useDispatch();

  const send = async () => {
    const text = input.trim();
    if (!text || loading) return;
    dispatch(addMessage({ role: "user", content: text }));
    dispatch(setInput(""));
    dispatch(setLoading(true));
    try {
      const res = await fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, thread_id: "main" }),
      });
      const data = await res.json();

      dispatch(
        addMessage({
          role: "assistant",
          content: data.reply || "(no reply)",
          tool_calls: data.tool_calls,
        })
      );

      if (data.extracted) {
        const e = data.extracted;
        dispatch(
          prefillFromAI({
            hcp_id: e.hcp_id ?? null,
            hcp_name: e.hcp_name ?? "",
            type: e.type ?? "Meeting",
            date: e.date ?? new Date().toISOString().slice(0, 10),
            topics: e.topics ?? "",
            sentiment: (e.sentiment as any) ?? "Neutral",
            outcomes: e.outcomes ?? "",
            follow_ups: e.follow_ups ?? "",
            materials: e.materials ?? "",
            samples: e.samples ?? "",
            last_saved_id: e.interaction_id ?? null,
          })
        );
      }

      if (Array.isArray(data.suggestions) && data.suggestions.length > 0) {
        dispatch(setSuggestions(data.suggestions));
      }
    } catch (err: any) {
      dispatch(addMessage({ role: "assistant", content: "Error: " + err.message }));
    } finally {
      dispatch(setLoading(false));
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 flex flex-col h-[820px]">
      <div className="px-4 py-3 border-b">
        <div className="text-sm font-semibold flex items-center gap-2">
          <span>🤖</span> AI Assistant
        </div>
        <div className="text-xs text-slate-500">Log interaction via chat</div>
      </div>

      <div className="flex-1 overflow-auto p-4 space-y-3">
        {messages.length === 0 && (
          <div className="text-xs text-slate-500 bg-slate-50 rounded-md p-3">
            Log interaction details here (e.g., "Met Dr. Sharma, discussed Product X
            efficacy, positive sentiment, shared brochure") or ask for help.
          </div>
        )}
        {messages.map((m, i) => (
          <div
            key={i}
            className={`text-sm rounded-md p-3 ${
              m.role === "user"
                ? "bg-blue-50 ml-6"
                : "bg-slate-50 mr-6"
            }`}
          >
            <div className="text-[10px] uppercase tracking-wide text-slate-500 mb-1">
              {m.role}
            </div>
            <div className="whitespace-pre-wrap">{m.content}</div>
            {m.tool_calls && m.tool_calls.length > 0 && (
              <div className="text-[11px] text-slate-500 mt-2">
                🔧 Tools used:{" "}
                {m.tool_calls.map((t) => t.name).join(", ")}
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="text-xs text-slate-400">Agent is thinking…</div>
        )}
      </div>

      <div className="border-t p-3 flex gap-2">
        <input
          className="flex-1 border border-slate-300 rounded-md px-3 py-2 text-sm"
          placeholder="Describe interaction..."
          value={input}
          onChange={(e) => dispatch(setInput(e.target.value))}
          onKeyDown={(e) => e.key === "Enter" && send()}
        />
        <button
          onClick={send}
          disabled={loading}
          className="px-4 py-2 bg-slate-800 text-white text-sm rounded-md disabled:opacity-50"
        >
          ⚡ Log
        </button>
      </div>
    </div>
  );
}
