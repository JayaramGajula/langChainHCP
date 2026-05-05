import { useEffect } from "react";
import { useSelector, useDispatch } from "react-redux";
import { RootState } from "../store";
import { reset } from "../features/interaction/interactionSlice";

const TYPES = ["Meeting", "Call", "Email", "Visit", "Conference"];

const lockedInput =
  "mt-1 w-full border border-slate-200 bg-slate-50 text-slate-700 rounded-md px-3 py-2 text-sm cursor-not-allowed";

export default function LogInteractionForm() {
  const f = useSelector((s: RootState) => s.interaction);
  const dispatch = useDispatch();

  useEffect(() => {
    fetch("/interactions/hcps").catch(() => {});
  }, []);

  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
      <div className="flex items-start justify-between mb-4">
        <h2 className="text-base font-semibold">Interaction Details</h2>
        <span className="text-[11px] px-2 py-1 rounded-md bg-blue-50 text-blue-700 border border-blue-200">
          🔒 AI-managed — use the Assistant →
        </span>
      </div>

      <div className="grid grid-cols-2 gap-4 mb-4">
        <div>
          <label className="text-xs font-medium text-slate-600">HCP Name</label>
          <input className={lockedInput} value={f.hcp_name} readOnly placeholder="—" />
        </div>
        <div>
          <label className="text-xs font-medium text-slate-600">Interaction Type</label>
          <select className={lockedInput} value={f.type} disabled>
            {TYPES.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="text-xs font-medium text-slate-600">Date</label>
          <input type="date" className={lockedInput} value={f.date} readOnly />
        </div>
        <div>
          <label className="text-xs font-medium text-slate-600">Time</label>
          <input type="time" className={lockedInput} value={f.time} readOnly />
        </div>
      </div>

      <div className="mb-4">
        <label className="text-xs font-medium text-slate-600">Attendees</label>
        <input className={lockedInput} value={f.attendees} readOnly placeholder="—" />
      </div>

      <div className="mb-4">
        <label className="text-xs font-medium text-slate-600">Topics Discussed</label>
        <textarea
          rows={3}
          className={lockedInput}
          value={f.topics}
          readOnly
          placeholder="—"
        />
        <button
          disabled
          className="mt-2 text-xs px-3 py-1.5 border border-slate-200 rounded-md bg-slate-50 text-slate-400 cursor-not-allowed"
        >
          🎙 Summarize from Voice Note (Requires Consent)
        </button>
      </div>

      <h3 className="text-sm font-semibold mt-6 mb-3">
        Materials Shared / Samples Distributed
      </h3>
      <div className="mb-3">
        <div className="flex items-center justify-between border border-slate-200 rounded-md p-3 bg-slate-50">
          <div>
            <div className="text-sm font-medium">Materials Shared</div>
            <div className="text-xs text-slate-500">
              {f.materials || "No materials added."}
            </div>
          </div>
          <button
            disabled
            className="text-xs px-3 py-1.5 border border-slate-200 rounded-md text-slate-400 cursor-not-allowed"
          >
            🔍 Search/Add
          </button>
        </div>
      </div>
      <div className="mb-4">
        <div className="flex items-center justify-between border border-slate-200 rounded-md p-3 bg-slate-50">
          <div>
            <div className="text-sm font-medium">Samples Distributed</div>
            <div className="text-xs text-slate-500">
              {f.samples || "No samples added."}
            </div>
          </div>
          <button
            disabled
            className="text-xs px-3 py-1.5 border border-slate-200 rounded-md text-slate-400 cursor-not-allowed"
          >
            ＋ Add Sample
          </button>
        </div>
      </div>

      <div className="mb-4">
        <label className="text-xs font-medium text-slate-600">
          Observed/Inferred HCP Sentiment
        </label>
        <div className="flex gap-6 mt-2">
          {(["Positive", "Neutral", "Negative"] as const).map((s) => (
            <label
              key={s}
              className="flex items-center gap-2 text-sm text-slate-600 cursor-not-allowed"
            >
              <input
                type="radio"
                name="sentiment"
                checked={f.sentiment === s}
                disabled
                readOnly
              />
              {s === "Positive" ? "🙂" : s === "Neutral" ? "😐" : "🙁"} {s}
            </label>
          ))}
        </div>
      </div>

      <div className="mb-4">
        <label className="text-xs font-medium text-slate-600">Outcomes</label>
        <textarea
          rows={2}
          className={lockedInput}
          value={f.outcomes}
          readOnly
          placeholder="—"
        />
      </div>

      <div className="mb-4">
        <label className="text-xs font-medium text-slate-600">Follow-up Actions</label>
        <textarea
          rows={2}
          className={lockedInput}
          value={f.follow_ups}
          readOnly
          placeholder="—"
        />
      </div>

      {f.ai_suggestions.length > 0 && (
        <div className="mb-4 border-t pt-3">
          <div className="text-xs font-semibold text-slate-600 mb-1">
            AI Suggested Follow-ups:
          </div>
          <ul className="text-xs text-blue-600 space-y-1">
            {f.ai_suggestions.map((s, i) => (
              <li key={i}>» {s}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="flex items-center justify-between mt-5 pt-4 border-t">
        <div className="text-xs text-slate-500">
          {f.last_saved_id
            ? `✅ Saved as interaction #${f.last_saved_id}`
            : "Tell the AI Assistant about your interaction to log it."}
        </div>
        <button
          onClick={() => dispatch(reset())}
          className="px-3 py-1.5 border border-slate-300 text-xs rounded-md hover:bg-slate-50"
        >
          Clear Form
        </button>
      </div>
    </div>
  );
}
