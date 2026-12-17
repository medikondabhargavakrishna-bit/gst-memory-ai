"""Client Compliance History component displaying filing timeline, notices, and patterns."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from agent.memory_manager import HindsightConfigurationError, HindsightMemoryManager, HindsightOperationError
from agent.risk_analyzer import GSTRiskAnalyzer
from services.client_service import ClientService


def render_client_view(
    client_service: ClientService,
    memory_manager: HindsightMemoryManager,
) -> None:
    """Render detailed filing history, notices, and recurring patterns for a client."""
    clients = client_service.get_all_clients()
    client_map = {f"{c['client_id']} — {c['business_name']}": c["client_id"] for c in clients}
    labels = list(client_map.keys())
    default_cid = st.session_state.get("selected_client_id", clients[0]["client_id"])
    default_idx = next((i for i, lbl in enumerate(labels) if client_map[lbl] == default_cid), 0)

    selected_label = st.selectbox("Select SME Client", options=labels, index=default_idx)
    client_id = client_map[selected_label]
    st.session_state["selected_client_id"] = client_id

    client = client_service.get_client(client_id)
    summary = client_service.summarize_client(client)
    patterns = GSTRiskAnalyzer.analyze_client_patterns(client)

    st.markdown(f"## {client['business_name']}")
    st.caption(
        f"**Client ID:** `{client['client_id']}` | **Synthetic GSTIN:** `{client['gstin']}` "
        f"(Demo Data) | **State:** {client['state']} | **Sector:** {client['business_type']} | "
        f"**Turnover:** {client['annual_turnover_bracket']}"
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Historical Filings", summary["filing_count"])
    m2.metric("Recorded Issues", summary["issue_count"])
    m3.metric("Alerts / Mock Notices", summary["notice_count"])
    m4.metric("Memory Bank ID", memory_manager.bank_id_for_client(client_id))

    # Sync single client to Hindsight
    col_sync, col_analyze = st.columns([1.6, 1.4])
    with col_sync:
        if st.button("Sync Client Filings to Hindsight Memory", width="stretch"):
            try:
                res = memory_manager.sync_client_history(client)
                st.success(
                    f"Retained {res['items_count']} filing records into Hindsight bank `{res['bank_id']}`."
                )
            except (HindsightConfigurationError, HindsightOperationError) as exc:
                st.error(str(exc))
    with col_analyze:
        if st.button("Analyze New Filing for This Client", type="primary", width="stretch"):
            st.session_state["active_page"] = "AI Filing Analysis"
            st.rerun()

    st.divider()

    # Recurring Pattern Detection Panel
    st.markdown("### Detected Historical Patterns")
    if not patterns:
        st.success(
            "Clean Compliance Baseline: No historical filing issues recorded for this client. "
            "No recurring compliance problems exist."
        )
    else:
        for pat in patterns:
            badge = "RECURRING" if pat["classification"] == "Recurring Pattern" else "ISOLATED"
            box_fn = st.warning if badge == "RECURRING" else st.info
            box_fn(
                f"**[{badge}] {pat['pattern']}** — Observed **{pat['occurrences']} time(s)** "
                f"in period(s): `{', '.join(pat['periods'])}`\n\n"
                f"- **Latest Root Cause:** {pat['latest_root_cause']}\n"
                f"- **Latest Resolution:** {pat['latest_resolution']}"
            )

    st.divider()

    # Filing History Table (GSTR-1, GSTR-3B, GSTR-9)
    st.markdown("### Return Filing & Notice Timeline")
    history = sorted(client.get("filing_history", []), key=lambda x: x["filing_period"])
    filter_type = st.multiselect(
        "Filter by Return Type",
        options=["GSTR-1", "GSTR-3B", "GSTR-9"],
        default=["GSTR-1", "GSTR-3B", "GSTR-9"],
    )
    filtered = [r for r in history if r["filing_type"] in filter_type]

    df_hist = pd.DataFrame(
        [
            {
                "Period": r["filing_period"],
                "Return": r["filing_type"],
                "Filing Date": r["date"],
                "Status": r["status"],
                "Issue Type": r.get("issue_type") or "Clean",
                "Synthetic Notice / Alert": r.get("notice_type") or "None",
                "Root Cause": r["root_cause"],
                "Resolution / Outcome": r["resolution"],
            }
            for r in filtered
        ]
    )
    st.dataframe(df_hist, width="stretch", hide_index=True)

    # Notice History Callout
    notices = [r for r in filtered if r.get("notice_type")]
    if notices:
        st.markdown("### Synthetic Notice & Alert Log")
        st.caption("All notices below are synthetic test records and do not represent official GST portal notices.")
        for rec in notices:
            with st.expander(f"{rec['filing_period']} — {rec['notice_type']} ({rec['filing_type']})"):
                st.write(f"**Status:** {rec['status']}")
                st.write(f"**Issue:** {rec.get('issue_type')}")
                st.write(f"**Root Cause:** {rec['root_cause']}")
                st.write(f"**Recorded Resolution:** {rec['resolution']}")
