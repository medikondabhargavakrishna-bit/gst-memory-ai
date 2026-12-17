"""Dashboard Home component showing firm-wide GST metrics and client portfolio."""

from __future__ import annotations

from collections import Counter
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

from services.client_service import ClientService


def render_dashboard(client_service: ClientService) -> None:
    """Render the CA practice compliance overview and 12-client directory."""
    st.markdown("## CA Practice Compliance Overview")
    st.caption(
        "Portfolio-wide compliance snapshot across 12 synthetic Indian SME clients. "
        "All business profiles, GSTINs, and filing records are fictional demo data."
    )

    overview = client_service.get_firm_overview()
    rows = client_service.get_dashboard_rows()
    clients = client_service.get_all_clients()

    # KPI Row
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total SME Clients", overview["total_clients"])
    c2.metric("Total Filing Records", overview["total_filing_records"])
    c3.metric("Clients w/ Recurring Issues", overview["clients_with_recurring_issues"])
    c4.metric("Open Historical Notices", overview["open_historical_notices"])
    c5.metric("Potential Recurring Risks", overview["potential_recurring_risks"])

    st.divider()

    # Charts Row
    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown("#### Compliance Issue Distribution (Synthetic Dataset)")
        issue_counter: Counter[str] = Counter()
        for client in clients:
            for rec in client.get("filing_history", []):
                if rec.get("issue_type"):
                    issue_counter[rec["issue_type"]] += 1

        issue_df = pd.DataFrame(
            [{"Issue Type": k, "Count": v} for k, v in issue_counter.most_common()]
        )
        if not issue_df.empty:
            fig_issues = px.bar(
                issue_df,
                x="Count",
                y="Issue Type",
                orientation="h",
                color_discrete_sequence=["#0F2942"],
            )
            fig_issues.update_layout(
                height=320,
                margin=dict(l=10, r=10, t=10, b=10),
                yaxis=dict(autorange="reversed"),
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_issues, width="stretch")

    with col_right:
        st.markdown("#### Client Risk Breakdown")
        df_rows = pd.DataFrame(rows)
        status_counts = (
            df_rows["has_recurring_issues"]
            .map({True: "Recurring Pattern Detected", False: "Clean / Isolated Only"})
            .value_counts()
            .reset_index()
        )
        status_counts.columns = ["Portfolio Segment", "Clients"]
        fig_pie = px.pie(
            status_counts,
            names="Portfolio Segment",
            values="Clients",
            hole=0.52,
            color="Portfolio Segment",
            color_discrete_map={
                "Recurring Pattern Detected": "#D97706",
                "Clean / Isolated Only": "#059669",
            },
        )
        fig_pie.update_layout(
            height=320,
            margin=dict(l=10, r=10, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_pie, width="stretch")

    st.divider()
    st.markdown("#### Managed SME Client Portfolio")

    display_df = pd.DataFrame(
        [
            {
                "Client ID": r["client_id"],
                "Business Name": r["business_name"],
                "Synthetic GSTIN": r["gstin"],
                "State": r["state"],
                "Business Type": r["business_type"],
                "Turnover": r["annual_turnover_bracket"],
                "Filings": r["filing_count"],
                "Issues": r["issue_count"],
                "Pattern Indicator": r["recurring_indicator"],
            }
            for r in rows
        ]
    )

    st.dataframe(display_df, width="stretch", hide_index=True)

    # Quick Client Selection
    st.markdown("#### Inspect or Analyze a Client")
    col_sel, col_b1, col_b2 = st.columns([3, 1.3, 1.3])
    client_options = {f"{c['client_id']} — {c['business_name']}": c["client_id"] for c in clients}
    current_label = next(
        (lbl for lbl, cid in client_options.items() if cid == st.session_state.get("selected_client_id")),
        list(client_options.keys())[0],
    )
    with col_sel:
        chosen_label = st.selectbox(
            "Select client",
            options=list(client_options.keys()),
            index=list(client_options.keys()).index(current_label),
            label_visibility="collapsed",
        )
        st.session_state["selected_client_id"] = client_options[chosen_label]

    with col_b1:
        if st.button("View Compliance History", width="stretch"):
            st.session_state["active_page"] = "Client Compliance History"
            st.rerun()
    with col_b2:
        if st.button("Run AI Filing Analysis", type="primary", width="stretch"):
            st.session_state["active_page"] = "AI Filing Analysis"
            st.rerun()
