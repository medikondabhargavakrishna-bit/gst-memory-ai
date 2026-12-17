"""Memory Explorer component making Hindsight storage and retrieval transparent."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from agent.gst_agent import AgentAnalysisResult
from agent.memory_manager import (
    HindsightConfigurationError,
    HindsightMemoryManager,
    HindsightOperationError,
)
from services.client_service import ClientService


def render_memory_explorer(
    client_service: ClientService,
    memory_manager: HindsightMemoryManager,
) -> None:
    """Render live Hindsight stored memories, retrieved query memories, and isolation checks."""
    st.markdown("## Hindsight Memory Explorer")
    st.caption(
        "Inspect what Hindsight stores per isolated client bank, what was retrieved for the latest "
        "query, and verify strict cross-client data isolation."
    )

    clients = client_service.get_all_clients()
    client_map = {f"{c['client_id']} — {c['business_name']}": c["client_id"] for c in clients}
    labels = list(client_map.keys())
    default_cid = st.session_state.get("selected_client_id", clients[0]["client_id"])
    default_idx = next((i for i, lbl in enumerate(labels) if client_map[lbl] == default_cid), 0)

    selected_label = st.selectbox("Inspect Client Memory Bank", options=labels, index=default_idx)
    client_id = client_map[selected_label]
    st.session_state["selected_client_id"] = client_id
    client = client_service.get_client(client_id)
    bank_id = memory_manager.bank_id_for_client(client_id)

    st.info(f"**Isolated Hindsight Bank ID:** `{bank_id}` | **Client:** {client['business_name']} (`{client['gstin']}`)")

    tab_recalled, tab_stored, tab_isolation = st.tabs(
        [
            "Latest Query Retrieval",
            "Stored Hindsight Memories (Live)",
            "Cross-Client Isolation Verification",
        ]
    )

    with tab_recalled:
        last_result: AgentAnalysisResult | None = st.session_state.get("last_analysis_result")
        recalled = memory_manager.get_last_recalled(client_id)
        if not recalled and last_result and last_result.client_id == client_id:
            recalled = last_result.recalled_memories

        if not recalled:
            st.info(
                "No recall query has been executed for this client in the current session yet. "
                "Run an analysis on the **AI Filing Analysis** page or test a live recall query below."
            )
        else:
            st.markdown(f"#### Memories Retrieved for Latest Query ({len(recalled)} result(s))")
            rows = [
                {
                    "Memory ID": m.memory_id,
                    "Source": m.source,
                    "Type": m.memory_type,
                    "Client": m.client_id,
                    "Period": m.filing_period,
                    "Issue": m.issue_type,
                    "Root Cause": m.root_cause,
                    "Resolution": m.resolution,
                    "Relevance / Scores": str(m.scores) if m.scores else "N/A",
                }
                for m in recalled
            ]
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

            if last_result and last_result.trace:
                with st.expander("Raw Hindsight Recall Trace"):
                    st.json(last_result.trace)

        st.markdown("#### Run Ad-Hoc Hindsight Recall Query")
        adhoc_query = st.text_input(
            "Recall Query",
            value=f"What recurring GST issues and root causes affected {client['business_name']}?",
        )
        if st.button("Execute Hindsight recall()", key="adhoc_recall_btn"):
            try:
                hits = memory_manager.recall_relevant_memories(client_id=client_id, query=adhoc_query)
                if not hits:
                    st.warning("Hindsight returned 0 memories. Ensure this client's records have been synced.")
                else:
                    st.success(f"Hindsight returned {len(hits)} relevant memory item(s) from `{bank_id}`.")
                    for h in hits:
                        st.markdown(
                            f"- **[{h.filing_period}] {h.issue_type}** (`{h.memory_type}`, doc `{h.document_id}`): "
                            f"{h.text} *(Scores: `{h.scores}`)*"
                        )
            except (HindsightConfigurationError, HindsightOperationError) as exc:
                st.error(str(exc))

    with tab_stored:
        st.markdown("#### Live Stored Memory Units (`client.list_memories`)")
        if st.button("Fetch Stored Memories from Hindsight", key="fetch_stored_btn"):
            try:
                units = memory_manager.list_stored_memories(client_id=client_id, limit=100)
                st.session_state[f"stored_units_{client_id}"] = units
            except (HindsightConfigurationError, HindsightOperationError) as exc:
                st.error(str(exc))

        units = st.session_state.get(f"stored_units_{client_id}")
        if units is None:
            st.caption("Click **Fetch Stored Memories from Hindsight** to query the live Hindsight bank.")
        elif len(units) == 0:
            st.warning(
                f"Bank `{bank_id}` currently contains 0 stored memory units. "
                "Use **Sync Client Filings to Hindsight Memory** on the Client History page or Sidebar."
            )
        else:
            stored_rows = [
                {
                    "Memory ID": u.memory_id,
                    "Type": u.memory_type,
                    "Client ID": u.client_id,
                    "Period": u.filing_period,
                    "Issue": u.issue_type,
                    "Document ID": u.document_id or "",
                    "Stored Text": u.text,
                    "Root Cause": u.root_cause,
                    "Resolution": u.resolution,
                    "Tags": ", ".join(u.tags),
                }
                for u in units
            ]
            st.dataframe(pd.DataFrame(stored_rows), width="stretch", hide_index=True)

    with tab_isolation:
        st.markdown("#### Verify Client Memory Bank Isolation")
        st.write(
            "Each SME client is assigned a dedicated Hindsight `bank_id` (`"
            f"{memory_manager.bank_prefix}-<client_id>`). Querying one client's bank for another "
            "client's private vendor or notice details must never return cross-client memories."
        )
        other_clients = [c for c in clients if c["client_id"] != client_id]
        other_map = {f"{c['client_id']} — {c['business_name']}": c["client_id"] for c in other_clients}
        target_other_lbl = st.selectbox("Cross-Check Against Other Client Bank", options=list(other_map.keys()))
        other_id = other_map[target_other_lbl]
        probe_term = st.text_input(
            "Private Term from Selected Client (e.g., supplier or business name)",
            value="Deccan Copper & Switchgear" if client_id == "CLT-001" else client["business_name"],
        )
        if st.button("Run Isolation Probe"):
            try:
                leaked = memory_manager.recall_relevant_memories(client_id=other_id, query=probe_term)
                matching_leak = [m for m in leaked if probe_term.lower() in m.text.lower() or m.client_id == client_id]
                if not matching_leak:
                    st.success(
                        f"Isolation Verified: Querying `{memory_manager.bank_id_for_client(other_id)}` "
                        f"for '{probe_term}' returned 0 records belonging to `{client_id}`."
                    )
                else:
                    st.error(f"Unexpected cross-client match found: {len(matching_leak)} record(s).")
            except (HindsightConfigurationError, HindsightOperationError) as exc:
                st.error(str(exc))
