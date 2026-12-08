"""CrewAI agents: Query Classifier and Policy Reviewer."""

import json
import re
from typing import Any

from crewai import Agent, Crew, Process, Task

from app.config import get_crewai_llm
from shared.groq_config import run_with_retries

VALID_LABELS = {"product", "billing", "exception"}


def _extract_json_dict(raw_output: Any) -> dict[str, Any]:
    """Parse a JSON object from CrewAI output text."""
    text = getattr(raw_output, "raw", str(raw_output)).strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1)
    else:
        brace_match = re.search(r"(\{.*\})", text, re.DOTALL)
        if brace_match:
            text = brace_match.group(1)
    return json.loads(text)


def run_query_classifier(ticket: dict[str, Any]) -> dict[str, str]:
    """Classify an incoming ticket strictly as 'product', 'billing', or 'exception'."""
    subject = str(ticket.get("subject", "")).strip()
    message = str(ticket.get("message", "")).strip()
    print(f"[CREWAI - CLASSIFIER] Classifying ticket: {subject!r}")

    llm = get_crewai_llm()
    classifier_agent = Agent(
        role="Query Classifier",
        goal="Classify incoming customer support tickets accurately into product, billing, or exception.",
        backstory=(
            "You are the intake triage specialist for NovaTech Gadgets support. "
            "You categorize every ticket cleanly so the right downstream pipeline runs."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )

    classify_task = Task(
        description=(
            "Classify the customer support ticket below into EXACTLY ONE label:\n"
            "- 'product': Questions about NovaBuds Pro or NovaWatch X features, setup, pairing, "
            "battery, charging, reset, water resistance, swimming safety, or hardware warranty.\n"
            "- 'billing': Questions about refunds, return windows, receipts, opened accessory returns, "
            "duplicate charges, invoices, payments, pricing, or tax/exemption billing inquiries.\n"
            "- 'exception': Empty/unintelligible messages, abusive/legal threats, or requests clearly "
            "unrelated to NovaTech Gadgets.\n\n"
            f"Subject: {subject}\n"
            f"Message: {message}\n\n"
            'Respond ONLY with valid JSON: {"label": "product"|"billing"|"exception", "rationale": "..."}'
        ),
        expected_output='Valid JSON object with keys "label" and "rationale".',
        agent=classifier_agent,
    )

    crew = Crew(
        agents=[classifier_agent],
        tasks=[classify_task],
        process=Process.sequential,
        verbose=False,
    )
    result = run_with_retries(crew.kickoff)

    label = "product"
    rationale = ""
    try:
        parsed = _extract_json_dict(result)
        candidate = str(parsed.get("label", "")).strip().lower()
        if candidate in VALID_LABELS:
            label = candidate
        rationale = str(parsed.get("rationale", "")).strip()
    except Exception as exc:
        raw_str = str(getattr(result, "raw", str(result))).lower()
        for candidate in ("billing", "exception", "product"):
            if candidate in raw_str:
                label = candidate
                break
        rationale = f"Fallback label extraction after parse error: {exc}"

    print(f"[CREWAI - CLASSIFIER] Result -> label={label!r} ({rationale})")
    return {"label": label, "rationale": rationale}


def run_policy_reviewer(state: dict[str, Any]) -> dict[str, Any]:
    """Enforce Policy > Manual > FAQ, rewrite violations, or escalate gaps."""
    ticket = state["ticket"]
    label = state["label"]
    initial_draft = state.get("draft", "")
    evidence = state.get("evidence", [])
    citations = state.get("citations", [])
    conflict_flag = bool(state.get("conflict_flag", False))
    missing_evidence = bool(state.get("missing_evidence", False))
    conflict_details = str(state.get("conflict_details", ""))

    print(
        f"[CREWAI - POLICY REVIEWER] Reviewing draft | conflict_flag={conflict_flag} | "
        f"missing_evidence={missing_evidence}"
    )

    # Deterministic early escalation when RAG found no relevant evidence
    if missing_evidence or not evidence:
        reason = (
            conflict_details
            or "No relevant evidence found in company Policy, Manual, or FAQ documents."
        )
        escalation_draft = (
            "Thank you for contacting NovaTech Gadgets Support. Your inquiry requires specialist "
            "human supervisor review because our standard policy and product documentation do not "
            "cover this topic. We have escalated your ticket for manual follow-up."
        )
        print(f"[CREWAI - POLICY REVIEWER] Escalating due to missing evidence: {reason}")
        return {
            "draft": escalation_draft,
            "status": "exception",
            "conflict_flag": conflict_flag,
            "changes_made": [],
            "escalation_reason": reason,
            "citations": citations,
        }

    formatted_evidence = "\n\n".join(
        f"- Authority: {item.get('authority', 'faq').upper()} (Rank {item.get('authority_rank', 3)})\n"
        f"  Citation: {item.get('citation')}\n"
        f"  Similarity: {item.get('similarity')}\n"
        f"  Text: {item.get('content')}"
        for item in evidence
    )

    llm = get_crewai_llm()
    reviewer_agent = Agent(
        role="Policy Reviewer",
        goal=(
            "Enforce strict document hierarchy Policy > Manual > FAQ, rewrite policy-violating "
            "or manual-violating promises, and escalate missing evidence without guessing."
        ),
        backstory=(
            "You are NovaTech Gadgets' senior compliance & policy auditor. You catch outdated FAQ "
            "promises (such as 30-day refunds or swim-safe claims) and ensure every customer reply "
            "strictly matches Company Policy first, Product Manual second, and FAQ last."
        ),
        llm=llm,
        verbose=False,
        allow_delegation=False,
    )

    review_task = Task(
        description=(
            "Audit the Support Specialist's preliminary draft against the retrieved evidence using "
            "the strict authority hierarchy:\n"
            "  1. POLICY (`company_policy.pdf`) — HIGHEST AUTHORITY\n"
            "  2. MANUAL (`product_manual.pdf`) — MEDIUM AUTHORITY\n"
            "  3. FAQ (`customer_faq.pdf`) — LOWEST AUTHORITY\n\n"
            "MANDATORY COMPLIANCE CHECKS:\n"
            "A. Refunds & Returns: Policy mandates a 14-day refund window from delivery with the "
            "original purchase receipt and original packaging; opened accessories (silicone ear tips, "
            "cables, straps, pucks, screen protectors) are strictly non-refundable unless dead-on-arrival "
            "within 48 hours. If the draft or FAQ mentions '30-day refund', 'no receipt required', or "
            "'opened accessories refundable', REWRITE the draft to enforce the 14-day policy and log "
            "the exact rewrite in `changes_made`.\n"
            "B. Water Resistance & Warranty: Manual specifies IPX4 splash-resistant ONLY (light rain "
            "and sweat) and explicitly warns devices are NOT waterproof or swim-proof (do not wear "
            "while swimming or showering; submersion voids the 1-year warranty). If the draft or FAQ "
            "claims 'safe for swimming' or 'safe for showers', REWRITE the draft to enforce the Manual "
            "and Policy warning and log the exact rewrite in `changes_made`.\n"
            "C. Missing Evidence / Unresolved Conflict: If the retrieved evidence does NOT actually "
            "answer the customer's core question (e.g., international corporate bulk tax exemptions, "
            "custom enterprise terms, or any topic absent from Policy/Manual/FAQ), set `status` to "
            "'exception', provide a concise `escalation_reason`, and write a safe escalation holding "
            "message in `final_draft` — NEVER guess!\n"
            "D. Preserve exact `[File Name, Page X / Section Y]` citations supporting the final answer.\n\n"
            f"Ticket Label: {label}\n"
            f"Customer Subject: {ticket.get('subject')}\n"
            f"Customer Message: {ticket.get('message')}\n"
            f"Specialist Conflict Flag: {conflict_flag}\n"
            f"Specialist Conflict Notes: {conflict_details}\n\n"
            f"Preliminary Draft:\n{initial_draft}\n\n"
            f"Retrieved Evidence:\n{formatted_evidence}\n\n"
            "Return ONLY valid JSON with keys:\n"
            "{\n"
            '  "status": "ready_for_approval" | "exception",\n'
            '  "final_draft": str,\n'
            '  "citations": [str],\n'
            '  "conflict_flag": bool,\n'
            '  "changes_made": [str],\n'
            '  "escalation_reason": str\n'
            "}"
        ),
        expected_output="Valid JSON compliance decision with final_draft, changes_made, and status.",
        agent=reviewer_agent,
    )

    crew = Crew(
        agents=[reviewer_agent],
        tasks=[review_task],
        process=Process.sequential,
        verbose=False,
    )
    result = run_with_retries(crew.kickoff)

    try:
        parsed = _extract_json_dict(result)
    except Exception as exc:
        print(f"[CREWAI - POLICY REVIEWER] JSON parse fallback due to {exc}")
        parsed = {
            "status": "exception",
            "final_draft": (
                "Your request has been escalated for human supervisor review due to a policy "
                "verification formatting fallback."
            ),
            "citations": citations,
            "conflict_flag": conflict_flag,
            "changes_made": [],
            "escalation_reason": f"Policy Reviewer parse error: {exc}",
        }

    status = str(parsed.get("status", "ready_for_approval")).strip().lower()
    if status not in {"ready_for_approval", "exception"}:
        status = "exception"

    final_draft = str(parsed.get("final_draft", initial_draft)).strip()
    reviewed_citations = [
        str(c) for c in parsed.get("citations", []) if str(c).strip()
    ] or citations
    changes_made = [str(c) for c in parsed.get("changes_made", []) if str(c).strip()]
    escalation_reason = str(parsed.get("escalation_reason", "")).strip()
    final_conflict = bool(parsed.get("conflict_flag", conflict_flag))

    if status == "exception" and not escalation_reason:
        escalation_reason = "Escalated by Policy Reviewer due to insufficient evidence or unresolved conflict."

    print(
        f"[CREWAI - POLICY REVIEWER] status={status} | conflict={final_conflict} | "
        f"changes_made={len(changes_made)}"
    )
    return {
        "draft": final_draft,
        "status": status,
        "citations": reviewed_citations,
        "conflict_flag": final_conflict,
        "changes_made": changes_made,
        "escalation_reason": escalation_reason,
    }
