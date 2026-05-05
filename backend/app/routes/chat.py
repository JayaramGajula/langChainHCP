from fastapi import APIRouter, HTTPException
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from ..schemas import ChatRequest, ChatResponse
from ..agent.graph import get_agent

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(req: ChatRequest):
    try:
        agent = get_agent()
    except Exception as e:
        raise HTTPException(500, f"Agent init failed: {e}. Did you set GROQ_API_KEY?")

    try:
        result = agent.invoke({"messages": [HumanMessage(content=req.message)]})
    except Exception as e:
        msg = str(e)
        if "tool_use_failed" in msg or "Failed to call a function" in msg:
            return ChatResponse(
                reply=(
                    "I had trouble formatting that as a single tool call. "
                    "Try splitting the request into two steps — "
                    "for example: 'Find Dr. Patel' then 'Show me his history'."
                ),
                tool_calls=[],
                extracted=None,
                suggestions=None,
            )
        raise HTTPException(500, f"Agent error: {e}")

    messages = result.get("messages", [])

    reply = ""
    tool_calls: list[dict] = []
    extracted = None
    suggestions: list[str] | None = None

    for msg in messages:
        if isinstance(msg, AIMessage):
            if msg.content:
                reply = msg.content
            for tc in getattr(msg, "tool_calls", []) or []:
                tool_calls.append({"name": tc.get("name"), "args": tc.get("args", {})})
        elif isinstance(msg, ToolMessage):
            content = msg.content
            if isinstance(content, str):
                try:
                    import json
                    parsed = json.loads(content)
                except Exception:
                    parsed = {"raw": content}
            else:
                parsed = content
            if isinstance(parsed, dict):
                if "extracted" in parsed:
                    extracted = parsed["extracted"]
                    extracted["interaction_id"] = parsed.get("interaction_id")
                if "suggestions" in parsed and isinstance(parsed["suggestions"], list):
                    suggestions = [str(s) for s in parsed["suggestions"] if s]

    return ChatResponse(
        reply=reply or "Done.",
        tool_calls=tool_calls,
        extracted=extracted,
        suggestions=suggestions,
    )
