"""AI Filing Analysis & Outcome Learning view powered by Hindsight and Groq."""

from __future__ import annotations

import streamlit as st

from agent.gst_agent import AgentAnalysisResult, GSTComplianceAgent
from agent.memory_manager import HindsightConfigurationError, HindsightOperationError
from services.client_service import ClientService
from services.gst_service import GST_ISSUE_TAXONOMY, SUPPORTED_FILING_TYPES


def render_analysis_view(
    client_service: ClientService,
    agent: GSTComplianceAgent,
) -> None:
    """Render new filing analysis form, Hindsight memory evidence, and outcome feedback."""
    st.markdown("## AI Filing Analysis & Outcome Learning")
    st.caption(
        "Submit a new filing issue for CA review. GST-Memory AI recalls relevant client-isolated "
        "memories from Hindsight before analyzing risk and generating recommendations."
    )

    clients = client_service.get_all_clients()
    client_map = {f"{c['client_id']} — {c['business_name']}": c["client_id"] for c in clients}
    labels = list(client_map.keys())
    default_cid = st.session_state.get("selected_client_id", clients[0]["client_id"])
    default_idx = next((i for i, lbl in enumerate(labels) if client_map[lbl] == default_cid), 0)

    # Quick Scenario Presets for Judges
    st.markdown("#### Quick Scenario Presets")
    p1, p2, p3 = st.columns(3)
    if p1.button("Recurring Case: Sri Lakshmi (ITC)", width="stretch"):
        st.session_state["selected_client_id"] = "CLT-001"
        st.session_state["analysis_period"] = "2026-12"
        st.session_state["analysis_return"] = "GSTR-3B"
        st.session_state["analysis_issue"] = "ITC mismatch"
        st.session_state["analysis_desc"] = (
            "December GSTR-2B shows Rs. 1,18,000 ITC missing from supplier Deccan Copper & "
            "Switchgear Pvt Ltd invoices ahead of GSTR-3B preparation."
        )
        st.rerun()
    if p2.button("Recurring Case: Deccan Precision (E-Way)", width="stretch"):
        st.session_state["selected_client_id"] = "CLT-002"
        st.session_state["analysis_period"] = "2026-12"
        st.session_state["analysis_return"] = "GSTR-1"
        st.session_state["analysis_issue"] = "E-way bill discrepancy"
        st.session_state["analysis_desc"] = (
            "E-way bill portal summary shows 3 active dispatch slips with vehicle and weight "
            "differences compared to final GSTR-1 invoice register."
        )
        st.rerun()
    if p3.button("Contrast Case: Narmada Foods (Clean)", width="stretch"):
        st.session_state["selected_client_id"] = "CLT-006"
        st.session_state["analysis_period"] = "2026-12"
        st.session_state["analysis_return"] = "GSTR-3B"
        st.session_state["analysis_issue"] = "ITC mismatch"
        st.session_state["analysis_desc"] = (
            "First-time minor Rs. 8,500 GSTR-2B difference noticed on a new packaging supplier invoice."
        )
        st.rerun()

    st.divider()

    selected_label = st.selectbox("Client", options=labels, index=default_idx)
    client_id = client_map[selected_label]
    st.session_state["selected_client_id"] = client_id
    client = client_service.get_client(client_id)

    col1, col2, col3 = st.columns(3)
    with col1:
        filing_period = st.text_input(
            "Filing Period (YYYY-MM)",
            value=st.session_state.get("analysis_period", "2026-12"),
        )
    with col2:
        default_ret = st.session_state.get("analysis_return", "GSTR-3B")
        ret_idx = SUPPORTED_FILING_TYPES.index(default_ret) if default_ret in SUPPORTED_FILING_TYPES else 1
        filing_type = st.selectbox("Return Type", options=list(SUPPORTED_FILING_TYPES), index=ret_idx)
    with col3:
        default_issue = st.session_state.get("analysis_issue", "ITC mismatch")
        issue_idx = GST_ISSUE_TAXONOMY.index(default_issue) if default_issue in GST_ISSUE_TAXONOMY else 0
        issue_type = st.selectbox("Issue Category", options=list(GST_ISSUE_TAXONOMY), index=issue_idx)

    issue_description = st.text_area(
        "New Filing Observation / CA Notes",
        value=st.session_state.get(
            "analysis_desc",
            "GSTR-2B reconciliation flagged missing inward invoices for the current filing period.",
        ),
        height=100,
    )

    col_opt1, col_opt2 = st.columns([1.5, 1.5])
    with col_opt1:
        recall_budget = st.select_slider(
            "Hindsight Recall Budget",
            options=["low", "mid", "high"],
            value="mid",
            help="Controls Hindsight TEMPR graph/temporal search depth.",
        )
    with col_opt2:
        store_obs = st.checkbox(
            "Also retain this new observation in Hindsight bank",
            value=False,
            help="Stores this new filing event into the client's Hindsight bank immediately.",
        )

    if st.button("Analyze Filing with Hindsight Memory", type="primary", width="stretch"):
        with st.spinner("Recalling client memories from Hindsight and analyzing risk..."):
            try:
                result = agent.analyze_new_filing(
                    client=client,
                    filing_period=filing_period.strip(),
                    filing_type=filing_type,
                    issue_type=issue_type,
                    issue_description=issue_description,
                    budget=recall_budget,
                    store_observation=store_obs,
                )
                st.session_state["last_analysis_result"] = result
            except (HindsightConfigurationError, HindsightOperationError) as exc:
                st.error(
                    f"**Hindsight Memory Error:** {exc}\n\n"
                    "Configure a valid `HINDSIGHT_BASE_URL` / `HINDSIGHT_API_KEY` in `.env` or the sidebar, "
                    "and ensure client histories are synced."
                )
            except ValueError as exc:
                st.warning(str(exc))

    result: AgentAnalysisResult | None = st.session_state.get("last_analysis_result")
    if result and result.client_id == client_id:
        st.divider()
        risk = result.risk_assessment

        # Risk Header
        r_col1, r_col2, r_col3, r_col4 = st.columns(4)
        r_col1.metric("Pattern Classification", risk.classification)
        r_col2.metric("Risk Level", risk.risk_level)
        r_col3.metric("Retrieved Memories", len(result.recalled_memories))
        r_col4.metric("Prior Failed Resolution", "Yes" if risk.failed_resolution_detected else "No")

        if result.llm_used:
            st.caption(f"Reasoning Engine: Groq (`{result.llm_model}`) grounded on Hindsight Bank `{result.bank_id}`")
        else:
            st.warning(f"Groq LLM unavailable ({result.llm_status_note}). Displaying deterministic Hindsight-backed analysis.")

        col_resp, col_mem = st.columns([1.35, 1.0])
        with col_resp:
            st.markdown("### Agent Compliance Analysis")
            st.markdown(result.agent_response)
            st.info(result.disclaimer)

        with col_mem:
            st.markdown("### Retrieved Hindsight Memory Evidence")
            st.caption(f"Bank: `{result.bank_id}` | Query: *{result.recall_query[:120]}...*")
            if not result.recalled_memories:
                st.info("No relevant prior compliance memories were retrieved for this query.")
            else:
                for idx, mem in enumerate(result.recalled_memories, start=1):
                    with st.expander(
                        f"#{idx} [{mem.filing_period}] {mem.issue_type} ({mem.memory_type})",
                        expanded=(idx <= 2),
                    ):
                        st.write(f"**Memory ID:** `{mem.memory_id}`")
                        st.write(f"**Document ID:** `{mem.document_id or 'N/A'}`")
                        st.write(f"**Memory Text:** {mem.text}")
                        st.write(f"**Root Cause:** {mem.root_cause}")
                        st.write(f"**Prior Resolution:** {mem.resolution}")
                        if mem.scores:
                            st.write(f"**Hindsight Relevance Scores:** `{mem.scores}`")
                        if mem.tags:
                            st.write(f"**Tags:** `{', '.join(mem.tags)}`")

        # Learning from Outcomes Section
        st.divider()
        st.markdown("### Record Resolution Outcome (Persistent Learning)")
        st.caption(
            "Record whether the corrective action worked or failed. Storing this outcome in Hindsight "
            "updates future recommendations for this client without modifying LLM weights."
        )
        with st.form("outcome_feedback_form"):
            out_effective = st.radio(
                "Did the previous / applied corrective action permanently resolve the root cause?",
                options=[
                    "No — issue recurred or follow-up proved insufficient",
                    "Yes — root cause permanently resolved",
                ],
                index=0,
            )
            out_root = st.text_input(
                "Root Cause Confirmation",
                value=risk.repeated_root_causes[0] if risk.repeated_root_causes else issue_description,
            )
            out_summary = st.text_area(
                "Outcome Details & Escalation Notes",
                value=(
                    "Vendor reminder alone did not stop GSTR-1 filing delays; escalated to vendor "
                    "finance head and instituted GST payment hold until GSTR-2B reflection."
                ),
            )
            submitted = st.form_submit_button("Save Outcome to Hindsight Memory")
            if submitted:
                is_effective = out_effective.startswith("Yes")
                try:
                    save_res = agent.record_resolution_outcome(
                        client=client,
                        filing_period=result.filing_period,
                        filing_type=result.filing_type,
                        issue_type=result.issue_type,
                        outcome_summary=out_summary,
                        resolution_effective=is_effective,
                        root_cause_note=out_root,
                    )
                    st.success(
                        f"Outcome retained in Hindsight bank `{save_res['bank_id']}` "
                        f"(Document ID: `{save_res['document_id']}`). Re-run analysis to observe updated recall!"
                    )
                except (HindsightConfigurationError, HindsightOperationError, ValueError) as exc:
                    st.error(f"Failed to record outcome: {exc}")
