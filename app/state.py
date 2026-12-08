"""Shared LangGraph state definition and FastAPI Pydantic models."""

from typing import Any, Literal, TypedDict

from pydantic import BaseModel, Field


class SupportState(TypedDict):
    """Shared state passed across LangGraph nodes and agents."""

    ticket: dict[str, Any]
    label: str
    evidence: list[dict[str, Any]]
    draft: str
    status: str
    citations: list[str]
    conflict_flag: bool
    changes_made: list[str]
    escalation_reason: str
    missing_evidence: bool
    conflict_details: str


class ProcessTicketRequest(BaseModel):
    """Inbound customer support ticket payload."""

    ticket_id: str | None = Field(default=None, description="Optional external ticket identifier.")
    customer_email: str = Field(..., description="Customer email address.")
    subject: str = Field(..., description="Ticket subject line.")
    message: str = Field(..., description="Customer support inquiry body.")


class ProcessTicketResponse(BaseModel):
    """Structured multi-agent pipeline result returned to n8n and UI callers."""

    ticket_id: str
    customer_email: str
    subject: str
    message: str
    label: Literal["product", "billing", "exception"]
    status: Literal["ready_for_approval", "exception"]
    draft: str
    citations: list[str]
    conflict_flag: bool
    changes_made: list[str]
    escalation_reason: str
    evidence: list[dict[str, Any]]


class LogOutcomeRequest(BaseModel):
    """Supervisor approval/rejection outcome payload sent by n8n."""

    ticket_id: str = Field(default="UNKNOWN")
    customer_email: str = Field(default="")
    subject: str = Field(default="")
    label: str = Field(default="unknown")
    decision: Literal["APPROVED", "REJECTED"]
    reason: str = Field(default="")
    final_reply: str = Field(default="")
    citations: list[str] | str = Field(default_factory=list)
    conflict_flag: bool = Field(default=False)
    changes_made: list[str] | str = Field(default_factory=list)
