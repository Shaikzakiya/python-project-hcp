"""
LangGraph agent that powers the conversational "Log Interaction" chat.

The agent's job: understand a rep's free-text chat message about an HCP
visit (or a request to edit/follow-up/prep), decide which tool(s) to call,
call them via the Groq-hosted LLM's tool-calling, and produce a natural
reply. This lets the same underlying data model be filled either through
the structured form OR through conversation.

Graph shape:

    START -> agent_node -> (conditional) -> tool_node -> agent_node -> ... -> END
                         -> (no tool needed) -> END
"""
import json
from typing import Annotated, TypedDict, List

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import settings
from app.agent.tools import ALL_TOOLS

SYSTEM_PROMPT = """You are the AI assistant embedded in the "Log Interaction" \
screen of a Healthcare Professional (HCP) CRM used by pharma field reps.

You help reps log HCP interactions conversationally instead of filling a form.
You have five tools:
- log_interaction: create a new interaction record from raw notes
- edit_interaction: modify a field on an existing interaction
- get_hcp_history: look up an HCP's past interactions for context
- schedule_follow_up: set a follow-up date/reminder on an interaction
- generate_call_prep_brief: produce a pre-visit briefing for an HCP

Guidelines:
- If the rep describes a visit/call ("Just met Dr. Sharma, discussed Cardiozan
  dosing, she wants samples next week"), call log_interaction with hcp_id
  (if known) and the raw text as raw_notes.
- If the rep asks to change something already logged, call edit_interaction.
- If they ask "what did we discuss with Dr. X last time", call get_hcp_history.
- If they mention a future date/reminder, call schedule_follow_up.
- If they ask you to prep them for a visit, call generate_call_prep_brief.
- After a tool call returns, summarize the result back to the rep in plain,
  friendly language. Keep replies concise.
"""


class AgentState(TypedDict):
    messages: Annotated[List, add_messages]
    hcp_id: str
    rep_id: str
    last_interaction_id: str


def build_llm():
    return ChatGroq(
        model=settings.groq_model,
        api_key=settings.groq_api_key,
        temperature=0.2,
    ).bind_tools(ALL_TOOLS)


def agent_node(state: AgentState):
    llm = build_llm()
    messages = state["messages"]
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
    response = llm.invoke(messages)
    return {"messages": [response]}


def should_continue(state: AgentState):
    last = state["messages"][-1]
    if getattr(last, "tool_calls", None):
        return "tools"
    return END


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(ALL_TOOLS))
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")
    return graph.compile()


_compiled_graph = None


def get_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
    return _compiled_graph


def run_agent(user_message: str, hcp_id: str = None, rep_id: str = None, prior_messages: list = None):
    """Invoke the compiled LangGraph agent with a new user message."""
    graph = get_graph()
    messages = (prior_messages or [])
    context = ""
    if hcp_id:
        context = f"[Context: hcp_id={hcp_id}, rep_id={rep_id}] "
    messages = messages + [HumanMessage(content=context + user_message)]

    result = graph.invoke({
        "messages": messages,
        "hcp_id": hcp_id or "",
        "rep_id": rep_id or "",
        "last_interaction_id": "",
    })

    final_messages = result["messages"]
    reply = final_messages[-1].content

    tool_calls_used = []
    interaction_id = None
    for m in final_messages:
        if getattr(m, "tool_calls", None):
            for tc in m.tool_calls:
                tool_calls_used.append(tc["name"])
        if getattr(m, "name", None) in ("log_interaction",) and isinstance(m.content, str):
            try:
                parsed = json.loads(m.content)
                if "interaction_id" in parsed:
                    interaction_id = parsed["interaction_id"]
            except Exception:
                pass

    return {
        "reply": reply,
        "tool_calls": tool_calls_used,
        "interaction_id": interaction_id,
        "messages": final_messages,
    }
