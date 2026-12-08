"""Lightweight Streamlit Viva Demo UI for NovaTech Customer Support & Escalation System."""

import os
import httpx
import streamlit as st

LANGGRAPH_API_URL = os.getenv("LANGGRAPH_API_URL", "http://langgraph-app:8000").rstrip("/")
N8N_WEBHOOK_ENDPOINT = os.getenv(
    "N8N_WEBHOOK_ENDPOINT", "http://n8n:5678/webhook/support-ticket"
)
DEFAULT_CUSTOMER_EMAIL = os.getenv("TEST_CUSTOMER_EMAIL", "customer@example.com")

DEMO_PRESETS = {
    "1. Standard Product Query (NovaBuds Pro)": {
        "subject": "NovaBuds Pro Bluetooth pairing and factory reset steps",
        "message": (
            "Hi NovaTech support, how do I pair my new NovaBuds Pro earbuds with my phone, "
            "what is the battery life, and how do I factory reset them if needed?"
        ),
    },
    "2. Policy vs FAQ Refund Rewrite (30-day -> 14-day)": {
        "subject": "Return opened NovaBuds Pro ear tips after 20 days without receipt",
        "message": (
            "Your website FAQ mentions a 30-day hassle-free refund even without a receipt. "
            "Can I return my opened NovaBuds Pro silicone ear tips after 20 days without a receipt?"
        ),
    },
    "3. Manual vs FAQ Conflict (Swimming with NovaWatch X)": {
        "subject": "Can I wear NovaWatch X while swimming laps?",
        "message": (
            "Your FAQ says NovaWatch X is safe for swimming and hot showers. "
            "Can I wear my NovaWatch X in the pool for swim workouts?"
        ),
    },
    "4. Missing Evidence Exception (Bulk Tax Exemption)": {
        "subject": "International corporate bulk tax exemption inquiry",
        "message": (
            "Our enterprise team is ordering 250 NovaWatch X units internationally. "
            "What is your official policy and documentation process for international corporate "
            "bulk tax exemptions?"
        ),
    },
}

st.set_page_config(
    page_title="NovaTech AI Support & Escalation Demo",
    page_icon="🛡️",
    layout="wide",
)

st.title("NovaTech Gadgets — Agentic Customer Support & Escalation System")
st.caption(
    "Multi-Agent RAG Architecture: CrewAI (Classifier & Policy Reviewer) + "
    "LangGraph + A2A SDK Specialist + ChromaDB + n8n Human-in-the-Loop"
)

with st.sidebar:
    st.header("System Health & Hierarchy")
    st.markdown("**Authority Rule:** `Policy > Manual > FAQ`")
    try:
        health_resp = httpx.get(f"{LANGGRAPH_API_URL}/health", timeout=3.0)
        if health_resp.status_code == 200:
            st.success(f"Backend Online: {LANGGRAPH_API_URL}")
        else:
            st.warning(f"Backend HTTP {health_resp.status_code}")
    except Exception as exc:
        st.error(f"Backend Unreachable: {exc}")

    st.divider()
    st.subheader("Quick Demo Presets")
    selected_preset = st.selectbox("Choose a viva scenario:", list(DEMO_PRESETS.keys()))
    if st.button("Load Preset into Form", use_container_width=True):
        st.session_state["subject_input"] = DEMO_PRESETS[selected_preset]["subject"]
        st.session_state["message_input"] = DEMO_PRESETS[selected_preset]["message"]

if "subject_input" not in st.session_state:
    st.session_state["subject_input"] = DEMO_PRESETS["1. Standard Product Query (NovaBuds Pro)"]["subject"]
if "message_input" not in st.session_state:
    st.session_state["message_input"] = DEMO_PRESETS["1. Standard Product Query (NovaBuds Pro)"]["message"]

col_form, col_result = st.columns([1, 1.3], gap="large")

with col_form:
    st.subheader("Submit Customer Support Ticket")
    customer_email = st.text_input("Customer Email", value=DEFAULT_CUSTOMER_EMAIL)
    subject = st.text_input("Subject", key="subject_input")
    message = st.text_area("Customer Message", height=160, key="message_input")

    btn_col1, btn_col2 = st.columns(2)
    run_direct = btn_col1.button("Run Agent Pipeline", type="primary", use_container_width=True)
    run_n8n = btn_col2.button("Trigger n8n Email Flow", use_container_width=True)

    if run_direct:
        with st.spinner("Running LangGraph -> CrewAI -> A2A Specialist -> Policy Reviewer..."):
            try:
                resp = httpx.post(
                    f"{LANGGRAPH_API_URL}/process-ticket",
                    json={
                        "customer_email": customer_email,
                        "subject": subject,
                        "message": message,
                    },
                    timeout=90.0,
                )
                resp.raise_for_status()
                st.session_state["last_result"] = resp.json()
            except Exception as exc:
                st.error(f"Pipeline call failed: {exc}")

    if run_n8n:
        with st.spinner("Triggering n8n webhook for Supervisor Email Approval..."):
            try:
                resp = httpx.post(
                    N8N_WEBHOOK_ENDPOINT,
                    json={
                        "customer_email": customer_email,
                        "subject": subject,
                        "message": message,
                    },
                    timeout=30.0,
                )
                if resp.status_code < 300:
                    st.success(
                        "n8n workflow triggered! Check the Supervisor email inbox for Approve/Reject links."
                    )
                else:
                    st.error(f"n8n webhook returned HTTP {resp.status_code}: {resp.text}")
            except Exception as exc:
                st.error(
                    f"Could not reach n8n webhook ({N8N_WEBHOOK_ENDPOINT}). "
                    f"Ensure the workflow is imported & Active in n8n. Error: {exc}"
                )

with col_result:
    st.subheader("Multi-Agent Trace & Compliance Output")
    result = st.session_state.get("last_result")
    if not result:
        st.info("Submit a ticket or load a viva preset on the left to inspect the pipeline result.")
    else:
        m1, m2, m3 = st.columns(3)
        m1.metric("Classifier Label", result["label"].upper())
        m2.metric("Final Status", result["status"].upper())
        m3.metric("Conflict Flag", "YES" if result["conflict_flag"] else "NO")

        if result["status"] == "exception":
            st.error(f"ESCALATED TO HUMAN SUPERVISOR: {result['escalation_reason']}")
        else:
            st.success("Grounded & Policy-Compliant — Ready for Human Supervisor Approval")

        st.markdown("**Reviewed Draft Reply:**")
        st.text_area("Draft", value=result["draft"], height=160, label_visibility="collapsed")

        if result["changes_made"]:
            st.warning("**Policy Reviewer Changes Made (Policy > Manual > FAQ):**")
            for change in result["changes_made"]:
                st.markdown(f"- {change}")

        st.markdown("**Exact RAG Citations:**")
        if result["citations"]:
            for cite in result["citations"]:
                st.code(cite, language=None)
        else:
            st.caption("No supporting citations found.")

        with st.expander("Retrieved Evidence Passages (ChromaDB)", expanded=False):
            for idx, item in enumerate(result.get("evidence", []), start=1):
                st.markdown(
                    f"**{idx}. [{item.get('authority', '').upper()}]** `{item.get('citation')}` "
                    f"(similarity: `{item.get('similarity')}`)"
                )
                st.write(item.get("content", ""))

st.divider()
st.subheader("Human Supervisor Decision Audit Log (`logs/ticket_outcomes.csv`)")
if st.button("Refresh Audit Log"):
    pass
try:
    out_resp = httpx.get(f"{LANGGRAPH_API_URL}/outcomes", timeout=5.0)
    if out_resp.status_code == 200:
        rows = out_resp.json().get("outcomes", [])
        if rows:
            st.dataframe(rows, use_container_width=True)
        else:
            st.caption("No supervisor decisions logged yet.")
except Exception as exc:
    st.caption(f"Unable to load outcomes: {exc}")
