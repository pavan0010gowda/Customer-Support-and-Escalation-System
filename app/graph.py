"""LangGraph StateGraph orchestrating Query Classifier -> A2A Specialist -> Policy Reviewer."""

import asyncio
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.a2a_client import query_support_specialist
from app.crew_agents import run_policy_reviewer, run_query_classifier
from app.state import SupportState


async def classify_ticket_node(state: SupportState) -> dict[str, Any]:
    """Node 1: Run CrewAI Query Classifier to label the ticket."""
    print(f"[LANGGRAPH] Entering node: classify_ticket ({state['ticket'].get('ticket_id')})")
    classification = await asyncio.to_thread(run_query_classifier, state["ticket"])
    return {"label": classification["label"]}


def route_after_classification(state: SupportState) -> str:
    """Conditional edge: route early exceptions to escalation; product/billing to A2A specialist."""
    label = state.get("label", "product")
    if label == "exception":
        print("[LANGGRAPH] Routing: classify_ticket -> escalate_ticket (early exception)")
        return "escalate_ticket"
    print(f"[LANGGRAPH] Routing: classify_ticket -> call_specialist (label={label})")
    return "call_specialist"


async def call_specialist_node(state: SupportState) -> dict[str, Any]:
    """Node 2: Query remote A2A Support Specialist server for RAG evidence & initial draft."""
    print(f"[LANGGRAPH] Entering node: call_specialist ({state['ticket'].get('ticket_id')})")
    specialist_result = await query_support_specialist(state["ticket"], state["label"])
    return {
        "evidence": specialist_result.get("evidence", []),
        "draft": specialist_result.get("draft", ""),
        "citations": specialist_result.get("citations", []),
        "conflict_flag": bool(specialist_result.get("conflict_flag", False)),
        "missing_evidence": bool(specialist_result.get("missing_evidence", False)),
        "conflict_details": str(specialist_result.get("conflict_details", "")),
    }


async def review_policy_node(state: SupportState) -> dict[str, Any]:
    """Node 3: Run CrewAI Policy Reviewer to enforce Policy > Manual > FAQ."""
    print(f"[LANGGRAPH] Entering node: review_policy ({state['ticket'].get('ticket_id')})")
    reviewed = await asyncio.to_thread(run_policy_reviewer, dict(state))
    return reviewed


def route_after_review(state: SupportState) -> str:
    """Conditional edge: route exception outcomes to escalate_ticket; others to finalize_response."""
    if state.get("status") == "exception":
        print("[LANGGRAPH] Routing: review_policy -> escalate_ticket")
        return "escalate_ticket"
    print("[LANGGRAPH] Routing: review_policy -> finalize_response")
    return "finalize_response"


async def escalate_ticket_node(state: SupportState) -> dict[str, Any]:
    """Terminal escalation node ensuring exception status and safe supervisor message."""
    reason = state.get("escalation_reason") or (
        "Ticket flagged as an exception or unsupported inquiry; escalating to human supervisor."
    )
    draft = state.get("draft") or (
        "Thank you for reaching out to NovaTech Gadgets Support. Your request requires review "
        "by a human supervisor and has been escalated."
    )
    print(f"[LANGGRAPH] Entering node: escalate_ticket | reason={reason}")
    return {
        "status": "exception",
        "escalation_reason": reason,
        "draft": draft,
    }


async def finalize_response_node(state: SupportState) -> dict[str, Any]:
    """Terminal approval-ready node preparing payload for n8n Human-in-the-Loop."""
    print(f"[LANGGRAPH] Entering node: finalize_response (status={state.get('status')})")
    return {"status": "ready_for_approval"}


def build_support_graph():
    """Compile and return the Customer Support LangGraph workflow."""
    graph = StateGraph(SupportState)
    graph.add_node("classify_ticket", classify_ticket_node)
    graph.add_node("call_specialist", call_specialist_node)
    graph.add_node("review_policy", review_policy_node)
    graph.add_node("escalate_ticket", escalate_ticket_node)
    graph.add_node("finalize_response", finalize_response_node)

    graph.add_edge(START, "classify_ticket")
    graph.add_conditional_edges(
        "classify_ticket",
        route_after_classification,
        {
            "call_specialist": "call_specialist",
            "escalate_ticket": "escalate_ticket",
        },
    )
    graph.add_edge("call_specialist", "review_policy")
    graph.add_conditional_edges(
        "review_policy",
        route_after_review,
        {
            "escalate_ticket": "escalate_ticket",
            "finalize_response": "finalize_response",
        },
    )
    graph.add_edge("escalate_ticket", END)
    graph.add_edge("finalize_response", END)

    return graph.compile()


support_graph = build_support_graph()
