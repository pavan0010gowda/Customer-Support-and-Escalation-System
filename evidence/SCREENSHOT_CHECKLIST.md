# Screenshot & Evidence Checklist (Assignment 2 — Problem 3)

Capture the following screenshots during your live Docker + n8n demo run and save them in `evidence/` (or insert them into your final report):

1. **`01_docker_compose_ps.png`**
   - Terminal output of `docker compose ps` showing all 4 services (`a2a-specialist`, `langgraph-app`, `n8n`, `streamlit-ui`) running and `healthy`.
2. **`02_a2a_agent_card.png`**
   - Browser or `curl http://localhost:8001/.well-known/agent.json` response showing the live NovaTech Support Specialist A2A Agent Card (`supported_interfaces`, `skills`, `capabilities`).
3. **`03_demo_cases_terminal.png`**
   - Terminal output of `docker compose exec langgraph-app python scripts/run_demo_cases.py` demonstrating:
     - Case 1: Standard Product Query (`product`, `ready_for_approval`, exact Manual citations)
     - Case 2: Policy vs FAQ Refund Rewrite (`30-day` -> `14-day`, `conflict_flag=True`, `changes_made` populated)
     - Case 3: Manual vs FAQ Conflict (`safe for swimming` -> `IPX4 splash-resistant, NOT swim-proof`, `conflict_flag=True`)
     - Case 4: Missing Evidence Exception (`international corporate bulk tax exemptions` -> `status=exception`)
4. **`04_streamlit_demo_ui.png`**
   - Browser view of `http://localhost:8501` showing the ticket submission form, Policy Reviewer rewrite log (`changes_made`), exact RAG citations, and retrieved ChromaDB evidence passages.
5. **`05_n8n_workflow_execution.png`**
   - n8n workflow canvas at `http://localhost:5678` showing `Customer Ticket Webhook` -> `Process Ticket via LangGraph` -> `Email Supervisor for Approval` -> `Wait for Supervisor Decision` -> `Supervisor Approved?` -> `Send Approved Email to Customer` -> `Log Approved Outcome`.
6. **`06_supervisor_approval_email.png`**
   - Real Gmail inbox screenshot of the **Human Supervisor** approval email containing the ticket details, classifier label, draft reply, exact citations, conflict/rewrite log, and **Approve** / **Reject** links.
7. **`07_customer_inbox_receipt.png`**
   - Real **Customer** test inbox screenshot confirming the final approved NovaTech support response arrived only after the supervisor clicked **Approve**.
8. **`08_ticket_outcomes_csv.png`**
   - Screenshot of `logs/ticket_outcomes.csv` (or Streamlit Audit Log table) showing both an `APPROVED` row and a `REJECTED` row (with customer email NOT sent on rejection).
