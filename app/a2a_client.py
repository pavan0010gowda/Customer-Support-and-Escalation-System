"""A2A SDK client communicating with the standalone a2a-specialist container."""

import json
from typing import Any
from uuid import uuid4

import httpx
from a2a.client import ClientConfig, ClientFactory
from a2a.helpers.proto_helpers import get_message_text, get_text_parts
from a2a.types import Message, Part, Role, SendMessageRequest

from app.config import A2A_SERVER_URL


def _extract_response_text(stream_event: Any) -> str:
    """Extract text payload from an A2A StreamResponse event."""
    if stream_event.HasField("message"):
        return get_message_text(stream_event.message)
    if stream_event.HasField("artifact_update"):
        return "\n".join(get_text_parts(stream_event.artifact_update.artifact.parts))
    if stream_event.HasField("status_update") and stream_event.status_update.status.HasField("message"):
        return get_message_text(stream_event.status_update.status.message)
    if stream_event.HasField("task"):
        task = stream_event.task
        if task.artifacts:
            return "\n".join(get_text_parts(task.artifacts[-1].parts))
        if task.status.HasField("message"):
            return get_message_text(task.status.message)
    return ""


async def query_support_specialist(ticket: dict[str, Any], label: str) -> dict[str, Any]:
    """Call the remote A2A Support Specialist via Agent Card discovery + JSON-RPC."""
    print(f"[A2A CLIENT -> SERVER] Discovering Agent Card & calling {A2A_SERVER_URL} (label={label})")

    payload = json.dumps(
        {
            "ticket_id": ticket.get("ticket_id"),
            "customer_email": ticket.get("customer_email"),
            "subject": ticket.get("subject"),
            "message": ticket.get("message"),
            "label": label,
        },
        ensure_ascii=False,
    )

    async with httpx.AsyncClient(timeout=60.0) as http_client:
        factory = ClientFactory(
            ClientConfig(
                streaming=False,
                polling=False,
                httpx_client=http_client,
            )
        )
        async with await factory.create_from_url(url=A2A_SERVER_URL) as client:
            request = SendMessageRequest(
                message=Message(
                    role=Role.ROLE_USER,
                    message_id=str(uuid4()),
                    parts=[Part(text=payload, media_type="application/json")],
                )
            )
            response_chunks: list[str] = []
            async for event in client.send_message(request):
                chunk_text = _extract_response_text(event)
                if chunk_text:
                    response_chunks.append(chunk_text)

    combined = "\n".join(response_chunks).strip()
    if not combined:
        raise RuntimeError("A2A Support Specialist returned an empty response.")

    parsed = json.loads(combined)
    print(
        f"[RAG CITATIONS] Specialist returned {len(parsed.get('citations', []))} citations | "
        f"conflict_flag={parsed.get('conflict_flag')} | missing_evidence={parsed.get('missing_evidence')}"
    )
    return parsed
