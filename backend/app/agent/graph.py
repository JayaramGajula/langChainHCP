"""LangGraph agent assembly."""
import os
from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent

from .prompts import SYSTEM_PROMPT
from .tools import ALL_TOOLS


_agent_singleton = None


def get_agent():
    """Lazy-build the ReAct agent with the 5 tools and Groq LLM."""
    global _agent_singleton
    if _agent_singleton is None:
        model = ChatGroq(
            model=os.getenv("GROQ_MODEL", "gemma2-9b-it"),
            temperature=0.0,
        )
        _agent_singleton = create_react_agent(
            model=model,
            tools=ALL_TOOLS,
            state_modifier=SYSTEM_PROMPT,
        )
    return _agent_singleton
