"""End-to-end tests for GSTComplianceAgent, recurrence detection, and outcome learning."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from agent.gst_agent import GSTComplianceAgent
from agent.memory_manager import HindsightMemoryManager
from services.client_service import ClientService
from services.llm_service import GroqLLMService
from tests.test_memory import StatefulFakeHindsightClient


class FakeGroqCompletions:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.last_messages: list[dict[str, str]] = []

    def create(self, **kwargs: Any) -> Any:
        if self.fail:
            raise RuntimeError("Groq service temporarily unavailable")
        self.last_messages = kwargs["messages"]
        prompt_text = self.last_messages[-1]["content"]
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=(
                            "### Compliance Finding\n"
                            "Memory-grounded test analysis.\n\n"
                            "### Historical Memory Evidence\n"
                            + ("Escalated due to failed resolution." if "Failed Resolution Detected: True" in prompt_text else "Based on retrieved bank records.")
                        )
                    )
                )
            ]
        )


def _build_fake_groq(fail: bool = False) -> tuple[GroqLLMService, FakeGroqCompletions]:
    completions = FakeGroqCompletions(fail=fail)
    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    return GroqLLMService(model="llama-3.3-70b-versatile", client_instance=fake_client), completions


def test_recurring_client_vs_clean_contrast_case() -> None:
    service = ClientService()
    memory_mgr = HindsightMemoryManager(client_instance=StatefulFakeHindsightClient())
    llm_svc, completions = _build_fake_groq()
    agent = GSTComplianceAgent(memory_manager=memory_mgr, llm_service=llm_svc)

    clt_001 = service.get_client("CLT-001")
    clt_006 = service.get_client("CLT-006")
    memory_mgr.sync_client_history(clt_001)
    memory_mgr.sync_client_history(clt_006)

    # Recurring client CLT-001
    res_recurring = agent.analyze_new_filing(
        client=clt_001,
        filing_period="2026-12",
        filing_type="GSTR-3B",
        issue_type="ITC mismatch",
        issue_description="GSTR-2B missing invoices from Deccan Copper & Switchgear Pvt Ltd.",
    )
    assert res_recurring.risk_assessment.is_recurring is True
    assert res_recurring.risk_assessment.prior_matching_count >= 2
    assert res_recurring.llm_used is True
    assert "Deccan Copper" in completions.last_messages[-1]["content"]

    # Clean contrast client CLT-006
    res_clean = agent.analyze_new_filing(
        client=clt_006,
        filing_period="2026-12",
        filing_type="GSTR-3B",
        issue_type="ITC mismatch",
        issue_description="First-time minor GSTR-2B timing difference on packaging vendor.",
    )
    assert res_clean.risk_assessment.is_recurring is False
    assert res_clean.risk_assessment.classification == "New Issue"
    assert res_clean.risk_assessment.risk_level == "LOW"


def test_single_isolated_incident_not_labeled_recurring() -> None:
    service = ClientService()
    memory_mgr = HindsightMemoryManager(client_instance=StatefulFakeHindsightClient())
    llm_svc, _ = _build_fake_groq()
    agent = GSTComplianceAgent(memory_manager=memory_mgr, llm_service=llm_svc)

    clt_009 = service.get_client("CLT-009")  # Has only 1 historical ITC timing issue
    memory_mgr.sync_client_history(clt_009)

    res = agent.analyze_new_filing(
        client=clt_009,
        filing_period="2026-12",
        filing_type="GSTR-3B",
        issue_type="ITC mismatch",
        issue_description="Minor ITC timing check.",
    )
    assert res.risk_assessment.is_recurring is False
    assert res.risk_assessment.classification == "Isolated Historical Incident"


def test_outcome_learning_changes_subsequent_analysis() -> None:
    service = ClientService()
    memory_mgr = HindsightMemoryManager(client_instance=StatefulFakeHindsightClient())
    llm_svc, _ = _build_fake_groq()
    agent = GSTComplianceAgent(memory_manager=memory_mgr, llm_service=llm_svc)

    clt_007 = service.get_client("CLT-007")  # Has 1 isolated HSN code error
    memory_mgr.sync_client_history(clt_007)

    # First check: isolated incident, not recurring
    first_res = agent.analyze_new_filing(
        client=clt_007,
        filing_period="2026-12",
        filing_type="GSTR-1",
        issue_type="HSN code error",
        issue_description="Fabrication job invoice flagged for HSN/SAC code mismatch.",
    )
    assert first_res.risk_assessment.is_recurring is False
    assert first_res.risk_assessment.failed_resolution_detected is False

    # Record failed resolution outcome in Hindsight
    agent.record_resolution_outcome(
        client=clt_007,
        filing_period="2026-12",
        filing_type="GSTR-1",
        issue_type="HSN code error",
        outcome_summary="Manual template reminder failed to prevent repeated HSN/SAC misentry.",
        resolution_effective=False,
        root_cause_note="Billing staff bypassed service SAC template.",
    )

    # Subsequent interaction must recall the failed resolution and escalate
    second_res = agent.analyze_new_filing(
        client=clt_007,
        filing_period="2026-12",
        filing_type="GSTR-1",
        issue_type="HSN code error",
        issue_description="Another HSN/SAC code check required before filing.",
    )
    assert second_res.risk_assessment.failed_resolution_detected is True
    assert second_res.risk_assessment.is_recurring is True
    assert second_res.risk_assessment.classification == "Escalated Recurring Issue"
    assert second_res.risk_assessment.risk_level == "HIGH"


def test_llm_unavailable_graceful_degradation_and_input_validation() -> None:
    service = ClientService()
    memory_mgr = HindsightMemoryManager(client_instance=StatefulFakeHindsightClient())
    llm_svc, _ = _build_fake_groq(fail=True)
    agent = GSTComplianceAgent(memory_manager=memory_mgr, llm_service=llm_svc)

    clt_001 = service.get_client("CLT-001")
    memory_mgr.sync_client_history(clt_001)

    res = agent.analyze_new_filing(
        client=clt_001,
        filing_period="2026-12",
        filing_type="GSTR-3B",
        issue_type="ITC mismatch",
        issue_description="Missing GSTR-2B ITC from Deccan Copper.",
    )
    assert res.llm_used is False
    assert res.llm_status_note is not None
    assert "Historical Memory Evidence" in res.agent_response
    assert len(res.recalled_memories) >= 1

    with pytest.raises(ValueError):
        agent.analyze_new_filing(
            client=clt_001,
            filing_period="12-2026",
            filing_type="GSTR-3B",
            issue_type="ITC mismatch",
            issue_description="Bad date format.",
        )
