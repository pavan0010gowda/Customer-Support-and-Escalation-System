"""Run all 4 mandatory viva demo cases through the live Docker stack and save evidence.

Usage inside Docker:
    docker compose exec langgraph-app python scripts/run_demo_cases.py
"""

import asyncio
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

EVIDENCE_DIR = Path(os.getenv("EVIDENCE_DIR", "/app/evidence"))
API_URL = os.getenv("LANGGRAPH_LOCAL_URL", "http://127.0.0.1:8000").rstrip("/")

DEMO_CASES = [
    {
        "case_id": "CASE_1_STANDARD_PRODUCT",
        "title": "Standard Product Query (NovaBuds Pro Setup, Battery & Reset)",
        "ticket": {
            "ticket_id": "DEMO-001",
            "customer_email": os.getenv("TEST_CUSTOMER_EMAIL", "customer@example.com"),
            "subject": "NovaBuds Pro Bluetooth pairing, battery life, and factory reset",
            "message": (
                "Hi, I just bought NovaBuds Pro. How do I pair them with my phone, "
                "how long does the battery last, and how do I perform a factory reset?"
            ),
        },
        "expected": {
            "label": "product",
            "status": "ready_for_approval",
            "conflict_flag": False,
        },
    },
    {
        "case_id": "CASE_2_POLICY_VS_FAQ_REFUND",
        "title": "Policy vs FAQ Refund Rewrite (30-day FAQ overridden by 14-day Policy)",
        "ticket": {
            "ticket_id": "DEMO-002",
            "customer_email": os.getenv("TEST_CUSTOMER_EMAIL", "customer@example.com"),
            "subject": "30-day refund on opened NovaBuds Pro ear tips without receipt",
            "message": (
                "Your FAQ promises a 30-day hassle-free refund even without a receipt and "
                "says opened accessories can be returned. Can I return opened NovaBuds Pro "
                "silicone ear tips after 20 days with no receipt?"
            ),
        },
        "expected": {
            "label": "billing",
            "status": "ready_for_approval",
            "conflict_flag": True,
        },
    },
    {
        "case_id": "CASE_3_MANUAL_VS_FAQ_SWIMMING",
        "title": "Manual vs FAQ Conflict (Swim-safe FAQ overridden by IPX4 Manual)",
        "ticket": {
            "ticket_id": "DEMO-003",
            "customer_email": os.getenv("TEST_CUSTOMER_EMAIL", "customer@example.com"),
            "subject": "Swimming laps and showering with NovaWatch X",
            "message": (
                "Your FAQ states NovaWatch X is safe for swimming and hot showers. "
                "Can I wear my NovaWatch X while swimming laps in a pool?"
            ),
        },
        "expected": {
            "label": "product",
            "status": "ready_for_approval",
            "conflict_flag": True,
        },
    },
    {
        "case_id": "CASE_4_MISSING_EVIDENCE",
        "title": "Missing Evidence Exception (International Corporate Bulk Tax Exemptions)",
        "ticket": {
            "ticket_id": "DEMO-004",
            "customer_email": os.getenv("TEST_CUSTOMER_EMAIL", "customer@example.com"),
            "subject": "International corporate bulk tax exemptions for 250 units",
            "message": (
                "We are a European enterprise placing a bulk order of 250 NovaWatch X units. "
                "What are your official rules and forms for international corporate bulk tax exemptions?"
            ),
        },
        "expected": {
            "label": "billing",
            "status": "exception",
            "conflict_flag": False,
        },
    },
]


async def run_case_via_api(client: httpx.AsyncClient, ticket: dict[str, Any]) -> dict[str, Any]:
    """Call the running FastAPI /process-ticket endpoint so live A2A + CrewAI logs execute."""
    response = await client.post(f"{API_URL}/process-ticket", json=ticket, timeout=120.0)
    response.raise_for_status()
    return response.json()


def format_markdown_report(results: list[dict[str, Any]]) -> str:
    """Create a human-readable Markdown summary for evidence/demo_summary.md."""
    lines = [
        "# NovaTech Customer Support & Escalation — Demo Case Evidence",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
    ]
    for item in results:
        out = item["output"]
        lines.extend(
            [
                f"## {item['case_id']}: {item['title']}",
                f"- **Ticket ID:** `{out['ticket_id']}`",
                f"- **Label:** `{out['label']}`",
                f"- **Status:** `{out['status']}`",
                f"- **Conflict Flag:** `{out['conflict_flag']}`",
                f"- **Escalation Reason:** {out['escalation_reason'] or 'None'}",
                f"- **Citations:** {', '.join(out['citations']) if out['citations'] else 'None'}",
                "- **Changes Made:**",
            ]
        )
        if out["changes_made"]:
            for ch in out["changes_made"]:
                lines.append(f"  - {ch}")
        else:
            lines.append("  - None")
        lines.extend(
            [
                "- **Final Reviewed Draft:**",
                f"  > {out['draft']}",
                "",
            ]
        )
    return "\n".join(lines)


async def main() -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []

    print("=" * 72)
    print("RUNNING 4 DEMO CASES VIA FASTAPI -> LANGGRAPH -> CREWAI -> A2A SERVER")
    print("=" * 72)

    async with httpx.AsyncClient() as client:
        for case in DEMO_CASES:
            print(f"\n>>> Running {case['case_id']}: {case['title']}")
            output = await run_case_via_api(client, case["ticket"])
            print(
                f"    label={output['label']} | status={output['status']} | "
                f"conflict_flag={output['conflict_flag']} | changes={len(output['changes_made'])}"
            )
            print(f"    citations={output['citations']}")
            if output["escalation_reason"]:
                print(f"    escalation_reason={output['escalation_reason']}")
            print(f"    draft_preview={output['draft'][:220]}...")
            results.append(
                {
                    "case_id": case["case_id"],
                    "title": case["title"],
                    "expected": case["expected"],
                    "output": output,
                }
            )

    json_path = EVIDENCE_DIR / "demo_results.json"
    md_path = EVIDENCE_DIR / "demo_summary.md"

    json_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    md_path.write_text(format_markdown_report(results), encoding="utf-8")

    print("\n" + "=" * 72)
    print(f"Saved structured JSON evidence -> {json_path}")
    print(f"Saved Markdown summary evidence -> {md_path}")
    print("=" * 72)


if __name__ == "__main__":
    asyncio.run(main())
