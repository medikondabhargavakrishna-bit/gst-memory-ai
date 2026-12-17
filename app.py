"""GST-Memory AI — Streamlit CA Compliance Dashboard & Hindsight Memory Explorer.

HackWithHyderabad 4.0 project powered by Hindsight by Vectorize and Groq.
"""

from __future__ import annotations

import logging
import os

import streamlit as st
from dotenv import load_dotenv

from agent.gst_agent import GSTComplianceAgent
from agent.memory_manager import (
    HindsightConfigurationError,
    HindsightMemoryManager,
    HindsightOperationError,
)
from components.analysis_view import render_analysis_view
from components.client_view import render_client_view
from components.dashboard import render_dashboard
from components.memory_explorer import render_memory_explorer
from services.client_service import ClientService
from services.gst_service import DOMAIN_DISCLAIMER
from services.llm_service import DEFAULT_GROQ_MODEL, GroqLLMService

load_dotenv()

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

st.set_page_config(
    page_title="GST-Memory AI | CA Compliance Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Financial SaaS Styling (Navy, White, Subtle Emerald Green)
st.markdown(
    """
    <style>
    .stApp {
        background-color: #F4F7FA;
    }
    [data-testid="stSidebar"] {
        background-color: #0F2942;
        color: #F8FAFC;
    }
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span {
        color: #F8FAFC !important;
    }
    [data-testid="stSidebar"] input {
        color: #0F2942 !important;
        background-color: #FFFFFF !important;
    }
    [data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #059669;
        border-radius: 8px;
        padding: 12px 16px;
        box-shadow: 0 1px 2px rgba(15, 41, 66, 0.05);
    }
    .saas-header {
        background: linear-gradient(90deg, #0F2942 0%, #163B5C 100%);
        color: #FFFFFF;
        padding: 18px 24px;
        border-radius: 10px;
        margin-bottom: 18px;
        border-bottom: 3px solid #059669;
    }
    .saas-header h1 {
        margin: 0;
        font-size: 1.65rem;
        color: #FFFFFF;
    }
    .saas-header p {
        margin: 4px 0 0 0;
        color: #CBD5E1;
        font-size: 0.92rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _get_config_value(session_key: str, env_key: str, default: str = "") -> str:
    """Resolve configuration from session state, environment variables, or Streamlit secrets."""
    val = st.session_state.get(session_key)
    if val:
        return str(val)
    env_val = os.getenv(env_key)
    if env_val:
        return env_val
    try:
        secret_val = st.secrets.get(env_key)
        if secret_val:
            return str(secret_val)
    except Exception:
        pass
    return default


def _get_services() -> tuple[ClientService, HindsightMemoryManager, GroqLLMService, GSTComplianceAgent]:
    """Initialize services using environment variables, Streamlit secrets, or sidebar overrides."""
    client_service = ClientService()

    hs_url = _get_config_value("cfg_hs_url", "HINDSIGHT_BASE_URL", "https://api.hindsight.vectorize.io")
    hs_key = _get_config_value("cfg_hs_key", "HINDSIGHT_API_KEY", "")
    hs_prefix = _get_config_value("cfg_hs_prefix", "HINDSIGHT_BANK_PREFIX", "gst-memory-ai")
    groq_key = _get_config_value("cfg_groq_key", "GROQ_API_KEY", "")
    groq_model = _get_config_value("cfg_groq_model", "GROQ_MODEL", DEFAULT_GROQ_MODEL)

    memory_manager = HindsightMemoryManager(base_url=hs_url, api_key=hs_key, bank_prefix=hs_prefix)
    llm_service = GroqLLMService(api_key=groq_key, model=groq_model)
    agent = GSTComplianceAgent(memory_manager=memory_manager, llm_service=llm_service)
    return client_service, memory_manager, llm_service, agent


def _render_demo_flow(client_service: ClientService, agent: GSTComplianceAgent) -> None:
    """Render the interactive 6-step hackathon demonstration walkthrough."""
    st.markdown("## Hackathon 6-Step Demonstration Guide")
    st.caption(
        "Follow these live steps to demonstrate persistent Hindsight memory, recurrence detection, "
        "outcome-aware escalation, and zero-hallucination contrast behavior."
    )

    sri_lakshmi = client_service.get_client("CLT-001")
    clean_client = client_service.get_client("CLT-006")

    st.markdown("### Step 1: Retain Historical Baseline into Hindsight (`CLT-001`)")
    st.write(
        "Store **Sri Lakshmi Electrical Traders** (`CLT-001`) historical filing records into its "
        "isolated Hindsight memory bank (`gst-memory-ai-clt-001`), including past ITC mismatches "
        "caused by supplier *Deccan Copper & Switchgear Pvt Ltd*."
    )
    if st.button("Step 1 — Retain CLT-001 History in Hindsight"):
        try:
            res = agent.memory.sync_client_history(sri_lakshmi)
            st.success(f"Retained {res['items_count']} records into Hindsight bank `{res['bank_id']}`.")
        except (HindsightConfigurationError, HindsightOperationError) as exc:
            st.error(str(exc))

    st.markdown("### Step 2 & 3: Recall Prior Incidents & Detect Recurring Vendor Pattern")
    st.write(
        "Submit a new `2026-12` **ITC mismatch** for `CLT-001`. Hindsight retrieves earlier incidents "
        "showing the same vendor-delay root cause."
    )
    if st.button("Step 2/3 — Analyze New 2026-12 ITC Mismatch for CLT-001"):
        try:
            res = agent.analyze_new_filing(
                client=sri_lakshmi,
                filing_period="2026-12",
                filing_type="GSTR-3B",
                issue_type="ITC mismatch",
                issue_description=(
                    "December GSTR-2B reconciliation shows Rs. 1,18,000 ITC missing on invoices "
                    "from Deccan Copper & Switchgear Pvt Ltd."
                ),
            )
            st.session_state["selected_client_id"] = "CLT-001"
            st.session_state["last_analysis_result"] = res
            st.success(
                f"Retrieved {len(res.recalled_memories)} memories | Classification: "
                f"**{res.risk_assessment.classification}** | Risk: **{res.risk_assessment.risk_level}**"
            )
            st.markdown(res.agent_response)
        except (HindsightConfigurationError, HindsightOperationError) as exc:
            st.error(str(exc))

    st.markdown("### Step 4: Store Failed Resolution Outcome in Hindsight")
    st.write(
        "Record that simple vendor email follow-ups did **not** permanently stop the delayed GSTR-1 "
        "filings, so Hindsight updates the client's memory with outcome effectiveness."
    )
    if st.button("Step 4 — Record Ineffective Follow-Up Outcome in Hindsight"):
        try:
            res = agent.record_resolution_outcome(
                client=sri_lakshmi,
                filing_period="2026-12",
                filing_type="GSTR-3B",
                issue_type="ITC mismatch",
                outcome_summary=(
                    "Previous routine email follow-up with Deccan Copper & Switchgear Pvt Ltd failed to "
                    "prevent repeat delay; CA escalated to vendor finance director and applied GST payment hold."
                ),
                resolution_effective=False,
                root_cause_note="Recurring supplier GSTR-1 late filing despite reminders.",
            )
            st.success(f"Outcome feedback saved to `{res['bank_id']}` (`{res['document_id']}`).")
        except (HindsightConfigurationError, HindsightOperationError) as exc:
            st.error(str(exc))

    st.markdown("### Step 5: Final Interaction — Outcome-Aware Escalated Recommendation")
    st.write(
        "Re-analyze a follow-on `2026-12` GSTR-3B ITC alert. The agent recalls BOTH the recurring "
        "pattern AND the failed resolution outcome, recommending escalated vendor controls."
    )
    if st.button("Step 5 — Re-Run Analysis After Outcome Feedback"):
        try:
            res = agent.analyze_new_filing(
                client=sri_lakshmi,
                filing_period="2026-12",
                filing_type="GSTR-3B",
                issue_type="ITC mismatch",
                issue_description="Follow-up pre-filing GSTR-2B check still shows pending supplier invoices.",
            )
            st.session_state["last_analysis_result"] = res
            st.success(
                f"Classification: **{res.risk_assessment.classification}** | "
                f"Failed Resolution Detected: **{res.risk_assessment.failed_resolution_detected}**"
            )
            st.markdown(res.agent_response)
        except (HindsightConfigurationError, HindsightOperationError) as exc:
            st.error(str(exc))

    st.markdown("### Step 6: Contrast Case — Clean Compliance Client (`CLT-006`)")
    st.write(
        "Sync and analyze **Narmada Food Processing Co.** (`CLT-006`), which has zero historical "
        "issues. Verify that the agent does **not** fabricate recurring warnings."
    )
    if st.button("Step 6 — Run Clean Contrast Case (CLT-006)"):
        try:
            agent.memory.sync_client_history(clean_client)
            res = agent.analyze_new_filing(
                client=clean_client,
                filing_period="2026-12",
                filing_type="GSTR-3B",
                issue_type="ITC mismatch",
                issue_description="First-time minor Rs. 8,500 GSTR-2B timing difference on a new supplier invoice.",
            )
            st.success(
                f"Classification: **{res.risk_assessment.classification}** | "
                f"Is Recurring: **{res.risk_assessment.is_recurring}** | Risk: **{res.risk_assessment.risk_level}**"
            )
            st.markdown(res.agent_response)
        except (HindsightConfigurationError, HindsightOperationError) as exc:
            st.error(str(exc))


def main() -> None:
    """Main Streamlit application entrypoint."""
    pages = [
        "Dashboard Home",
        "Client Compliance History",
        "AI Filing Analysis",
        "Memory Explorer",
        "Hackathon Demo Script",
    ]
    if "active_page" not in st.session_state:
        st.session_state["active_page"] = "Dashboard Home"
    if "selected_client_id" not in st.session_state:
        st.session_state["selected_client_id"] = "CLT-001"

    with st.sidebar:
        st.markdown("## GST-Memory AI")
        st.caption("Persistent Compliance Memory for Indian CAs")

        current_page = st.session_state["active_page"]
        nav_choice = st.radio(
            "Navigation",
            options=pages,
            index=pages.index(current_page) if current_page in pages else 0,
        )
        st.session_state["active_page"] = nav_choice

        st.divider()
        st.markdown("### Runtime Configuration")
        with st.expander("Hindsight & Groq Credentials", expanded=False):
            st.text_input(
                "Hindsight Base URL",
                value=_get_config_value("cfg_hs_url", "HINDSIGHT_BASE_URL", "https://api.hindsight.vectorize.io"),
                key="cfg_hs_url",
            )
            st.text_input(
                "Hindsight API Key",
                value=_get_config_value("cfg_hs_key", "HINDSIGHT_API_KEY", ""),
                type="password",
                key="cfg_hs_key",
            )
            st.text_input(
                "Groq API Key",
                value=_get_config_value("cfg_groq_key", "GROQ_API_KEY", ""),
                type="password",
                key="cfg_groq_key",
            )
            st.text_input(
                "Groq Model",
                value=_get_config_value("cfg_groq_model", "GROQ_MODEL", DEFAULT_GROQ_MODEL),
                key="cfg_groq_model",
            )

        client_service, memory_manager, llm_service, agent = _get_services()

        if st.button("Test Hindsight Connection", width="stretch"):
            st.session_state["hs_health"] = memory_manager.check_connection()

        hs_health = st.session_state.get("hs_health")
        if hs_health:
            if hs_health["connected"]:
                st.success(f"Hindsight Connected (v{hs_health['version']})")
            else:
                st.error(f"Hindsight Offline: {hs_health['error']}")
        else:
            if memory_manager.is_configured():
                st.info("Hindsight configured (click Test to verify)")
            else:
                st.warning("Hindsight API key / server not configured")

        if llm_service.is_configured():
            st.success(f"Groq Configured ({llm_service.model})")
        else:
            st.warning("Groq API key not configured")

        st.divider()
        if st.button("Sync All 12 Clients to Hindsight", width="stretch"):
            try:
                clients = client_service.get_all_clients()
                results = memory_manager.sync_all_clients(clients)
                total_items = sum(r.get("items_count", 0) for r in results)
                st.success(f"Synced {len(results)} client banks ({total_items} items).")
            except (HindsightConfigurationError, HindsightOperationError) as exc:
                st.error(str(exc))

    # Top Header
    st.markdown(
        """
        <div class="saas-header">
            <h1>GST-Memory AI — Intelligent CA Compliance Workspace</h1>
            <p>Persistent Client-Isolated Memory (Hindsight by Vectorize) &bull; Outcome-Aware Reasoning (Groq) &bull; Synthetic Demo Portfolio</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page = st.session_state["active_page"]
    if page == "Dashboard Home":
        render_dashboard(client_service)
    elif page == "Client Compliance History":
        render_client_view(client_service, memory_manager)
    elif page == "AI Filing Analysis":
        render_analysis_view(client_service, agent)
    elif page == "Memory Explorer":
        render_memory_explorer(client_service, memory_manager)
    elif page == "Hackathon Demo Script":
        _render_demo_flow(client_service, agent)

    st.divider()
    st.caption(DOMAIN_DISCLAIMER)


if __name__ == "__main__":
    main()
