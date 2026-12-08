"""Standalone A2A Support Specialist server built with a2a-sdk and FastAPI."""

import os

from fastapi import FastAPI
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import (
    add_a2a_routes_to_fastapi,
    create_agent_card_routes,
    create_jsonrpc_routes,
)
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentSkill,
)
from a2a.utils.constants import TransportProtocol

from a2a_specialist.agent_executor import SupportSpecialistExecutor


def build_agent_card() -> AgentCard:
    """Create the A2A AgentCard describing the Support Specialist capabilities."""
    public_url = os.getenv("A2A_PUBLIC_URL", "http://a2a-specialist:8001").rstrip("/")
    return AgentCard(
        name="NovaTech Support Specialist",
        description=(
            "Remote A2A specialist that retrieves NovaTech Policy, Product Manual, "
            "and FAQ evidence from ChromaDB and returns grounded drafts with citations."
        ),
        version="1.0.0",
        supported_interfaces=[
            AgentInterface(
                url=f"{public_url}/",
                protocol_binding=TransportProtocol.JSONRPC.value,
                protocol_version="1.0",
            )
        ],
        capabilities=AgentCapabilities(streaming=False),
        default_input_modes=["text/plain", "application/json"],
        default_output_modes=["text/plain", "application/json"],
        skills=[
            AgentSkill(
                id="rag_support_lookup",
                name="Grounded RAG Support Lookup",
                description=(
                    "Retrieves top-k passages from ChromaDB across Policy, Manual, and FAQ, "
                    "returns exact [File, Page / Section] citations, and flags conflicts."
                ),
                tags=["rag", "chromadb", "citations", "customer-support"],
                examples=[
                    "What is NovaTech's refund window and opened accessories policy?",
                    "Is NovaWatch X safe for swimming?",
                ],
            )
        ],
    )


def create_app() -> FastAPI:
    """Assemble the FastAPI + A2A SDK server app."""
    agent_card = build_agent_card()
    request_handler = DefaultRequestHandler(
        agent_executor=SupportSpecialistExecutor(),
        task_store=InMemoryTaskStore(),
        agent_card=agent_card,
    )

    fastapi_app = FastAPI(
        title="NovaTech A2A Support Specialist",
        version="1.0.0",
    )

    # Expose both standard A2A v1.0 (/.well-known/agent-card.json) and /.well-known/agent.json
    card_routes = create_agent_card_routes(agent_card)
    card_routes.extend(
        create_agent_card_routes(agent_card, card_url="/.well-known/agent.json")
    )

    add_a2a_routes_to_fastapi(
        fastapi_app,
        agent_card_routes=card_routes,
        jsonrpc_routes=create_jsonrpc_routes(
            request_handler,
            rpc_url="/",
            enable_v0_3_compat=True,
        ),
    )

    @fastapi_app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "a2a-specialist"}

    return fastapi_app


app = create_app()
