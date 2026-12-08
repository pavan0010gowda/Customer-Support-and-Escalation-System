"""A2A AgentExecutor implementing the Support Specialist RAG & drafting logic."""

import asyncio
import json
import os
import re
from typing import Any

from groq import Groq
from typing_extensions import override

from a2a.helpers.proto_helpers import new_text_message
from a2a.server.agent_execution import AgentExecutor
from a2a.server.agent_execution.context import RequestContext
from a2a.server.events.event_queue_v2 import EventQueue

from a2a_specialist.rag import retrieve_evidence
from shared.groq_config import get_groq_api_key, resolve_groq_model, run_with_retries

LOW_SIMILARITY_THRESHOLD = 0.28


def _extract_json(raw_text: str) -> dict[str, Any]:
    """Parse JSON from an LLM response, stripping optional markdown fences."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_match = re.search(r"(\{.*\})", cleaned, re.DOTALL)
        if brace_match:
            cleaned = brace_match.group(1)
    return json.loads(cleaned)


class SupportSpecialistAgent:
    """Grounded RAG specialist powered by ChromaDB and Groq."""

    def __init__(self) -> None:
        self.model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        self.api_key = os.getenv("GROQ_API_KEY", "")

    def _get_client(self) -> tuple[Groq, str]:
        api_key = get_groq_api_key()
        active_model = resolve_groq_model(self.model.removeprefix("groq/"), api_key)
        return Groq(api_key=api_key), active_model

    def process_ticket_sync(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Retrieve evidence from ChromaDB and produce a cited initial draft."""
        subject = str(payload.get("subject", "")).strip()
        message = str(payload.get("message", "")).strip()
        label = str(payload.get("label", "product")).strip()
        query_text = f"{subject}\n{message}".strip()

        print(f"[A2A SERVER] Support Specialist received ({label}) query: {subject!r}")
        rag_result = retrieve_evidence(query_text, top_k=6)
        passages = rag_result["passages"]
        max_sim = rag_result["max_similarity"]

        if not passages or max_sim < LOW_SIMILARITY_THRESHOLD:
            print(
                f"[A2A SERVER] Insufficient RAG evidence (max_similarity={max_sim:.4f} < {LOW_SIMILARITY_THRESHOLD})"
            )
            return {
                "draft": (
                    "Insufficient evidence in NovaTech company documents to answer this request "
                    "accurately without guessing."
                ),
                "evidence": passages,
                "citations": [],
                "conflict_flag": False,
                "missing_evidence": True,
                "conflict_details": "No retrieved passage meets the relevance threshold for this topic.",
            }

        context_blocks = []
        for idx, p in enumerate(passages, start=1):
            context_blocks.append(
                f"Passage {idx} | Authority: {p['authority'].upper()} | "
                f"Citation: {p['citation']} | Similarity: {p['similarity']}\n{p['content']}"
            )
        formatted_context = "\n\n".join(context_blocks)

        system_prompt = (
            "You are the NovaTech Gadgets Level-1 Support Specialist (RAG Retrieval Agent).\n"
            "Your job is to inspect the retrieved company passages and produce a grounded initial draft.\n"
            "STRICT RULES:\n"
            "1. Use ONLY facts present in the retrieved passages. Never invent numbers, policies, or exceptions.\n"
            "2. Always attach exact citation tags like [company_policy.pdf, Page 1 / Section 1.1: Return and Refund Eligibility].\n"
            "3. Check whether the retrieved passages contradict each other (e.g., FAQ says 30-day refund or safe for swimming, "
            "while Policy says 14-day refund or Manual says IPX4 splash-resistant / NOT swim-proof).\n"
            "4. If two passages contradict each other, set conflict_flag=true, summarize the exact contradiction in conflict_details, "
            "and in initial_draft state both the customer-referenced FAQ statement and the authoritative Policy/Manual text with citations "
            "so the downstream Policy Reviewer can enforce Policy > Manual > FAQ.\n"
            "5. If the passages do NOT actually answer the customer's core question (for example, corporate/international bulk tax exemptions "
            "or an unsupported policy topic), set missing_evidence=true, conflict_flag=false, and state clearly in initial_draft that company "
            "documents do not cover this topic.\n"
            "6. Return ONLY valid JSON with keys:\n"
            '{"initial_draft": str, "used_citations": [str], "conflict_flag": bool, "missing_evidence": bool, "conflict_details": str}'
        )

        user_prompt = (
            f"Ticket Category: {label}\n"
            f"Subject: {subject}\n"
            f"Customer Message: {message}\n\n"
            f"Retrieved Company Passages:\n{formatted_context}"
        )

        client, active_model = self._get_client()
        completion = run_with_retries(
            lambda: client.chat.completions.create(
                model=active_model,
                temperature=0.0,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        )
        raw_content = completion.choices[0].message.content or "{}"

        try:
            parsed = _extract_json(raw_content)
        except Exception as exc:
            print(f"[A2A SERVER] Warning: JSON parse fallback due to {exc}")
            parsed = {
                "initial_draft": raw_content,
                "used_citations": rag_result["citations"],
                "conflict_flag": len(rag_result["authorities_found"]) > 1,
                "missing_evidence": False,
                "conflict_details": "Parsed raw specialist response.",
            }

        used_citations = [
            str(c) for c in parsed.get("used_citations", []) if str(c).strip()
        ] or rag_result["citations"]

        return {
            "draft": str(parsed.get("initial_draft", "")).strip(),
            "evidence": passages,
            "citations": used_citations,
            "conflict_flag": bool(parsed.get("conflict_flag", False)),
            "missing_evidence": bool(parsed.get("missing_evidence", False)),
            "conflict_details": str(parsed.get("conflict_details", "")).strip(),
        }


class SupportSpecialistExecutor(AgentExecutor):
    """a2a-sdk AgentExecutor wrapping SupportSpecialistAgent."""

    def __init__(self) -> None:
        self.agent = SupportSpecialistAgent()

    @override
    async def execute(
        self, context: RequestContext, event_queue: EventQueue
    ) -> None:
        raw_input = context.get_user_input()
        try:
            payload = json.loads(raw_input)
        except json.JSONDecodeError:
            payload = {"subject": "Support Query", "message": raw_input, "label": "product"}

        result = await asyncio.to_thread(self.agent.process_ticket_sync, payload)
        await event_queue.enqueue_event(
            new_text_message(
                json.dumps(result, ensure_ascii=False),
                media_type="application/json",
                context_id=context.context_id,
                task_id=context.task_id,
            )
        )

    @override
    async def cancel(
        self, context: RequestContext, event_queue: EventQueue
    ) -> None:
        raise NotImplementedError("Task cancellation is not supported by SupportSpecialistExecutor.")
