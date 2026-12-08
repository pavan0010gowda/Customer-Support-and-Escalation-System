"""FastAPI backend wrapping LangGraph, CrewAI agents, A2A client, and CSV logging."""

from uuid import uuid4

from fastapi import FastAPI, HTTPException

from app.config import A2A_SERVER_URL
from app.graph import support_graph
from app.outcome_logger import append_outcome, read_outcomes
from app.state import (
    LogOutcomeRequest,
    ProcessTicketRequest,
    ProcessTicketResponse,
)

app = FastAPI(
    title="NovaTech Customer Support & Escalation API",
    version="1.0.0",
)


@app.get("/health")
def health() -> dict[str, str]:
    """Container healthcheck endpoint."""
    return {
        "status": "ok",
        "service": "langgraph-app",
        "a2a_server_url": A2A_SERVER_URL,
    }


@app.post("/process-ticket", response_model=ProcessTicketResponse)
async def process_ticket(request: ProcessTicketRequest) -> ProcessTicketResponse:
    """Run the full LangGraph + CrewAI + A2A RAG pipeline on an inbound ticket."""
    ticket_id = request.ticket_id or f"TKT-{uuid4().hex[:8].upper()}"
    initial_state = {
        "ticket": {
            "ticket_id": ticket_id,
            "customer_email": request.customer_email,
            "subject": request.subject,
            "message": request.message,
        },
        "label": "product",
        "evidence": [],
        "draft": "",
        "status": "pending",
        "citations": [],
        "conflict_flag": False,
        "changes_made": [],
        "escalation_reason": "",
        "missing_evidence": False,
        "conflict_details": "",
    }

    print(f"[LANGGRAPH] Starting ticket pipeline for {ticket_id}: {request.subject!r}")
    try:
        final_state = await support_graph.ainvoke(initial_state)
    except Exception as exc:
        print(f"[LANGGRAPH] Pipeline error for {ticket_id}: {exc}")
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return ProcessTicketResponse(
        ticket_id=ticket_id,
        customer_email=request.customer_email,
        subject=request.subject,
        message=request.message,
        label=final_state["label"],
        status=final_state["status"],
        draft=final_state["draft"],
        citations=final_state.get("citations", []),
        conflict_flag=bool(final_state.get("conflict_flag", False)),
        changes_made=final_state.get("changes_made", []),
        escalation_reason=final_state.get("escalation_reason", ""),
        evidence=final_state.get("evidence", []),
    )


@app.post("/log-outcome")
def log_outcome(request: LogOutcomeRequest) -> dict[str, object]:
    """Record supervisor APPROVED or REJECTED decision from n8n into ticket_outcomes.csv."""
    saved_row = append_outcome(request.model_dump())
    return {"status": "logged", "record": saved_row}


@app.get("/outcomes")
def list_outcomes(limit: int = 50) -> dict[str, object]:
    """Return recent supervisor outcomes from logs/ticket_outcomes.csv."""
    rows = read_outcomes(limit=limit)
    return {"count": len(rows), "outcomes": rows}
