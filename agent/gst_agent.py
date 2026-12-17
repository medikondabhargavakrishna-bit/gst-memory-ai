"""Main GST Compliance AI Agent orchestrating Hindsight memory and Groq reasoning."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from agent.memory_manager import (
    HindsightMemoryManager,
    MemoryRecord,
)
from agent.prompt_templates import (
    GST_COMPLIANCE_SYSTEM_PROMPT,
    build_analysis_user_prompt,
)
from agent.risk_analyzer import GSTRiskAnalyzer, RiskAssessment
from services.gst_service import DOMAIN_DISCLAIMER, validate_filing_period
from services.llm_service import (
    GroqLLMService,
    LLMConfigurationError,
    LLMServiceError,
)

logger = logging.getLogger(__name__)


@dataclass
class AgentAnalysisResult:
    """Complete output from analyzing a new GST filing against Hindsight memory."""

    client_id: str
    business_name: str
    bank_id: str
    filing_period: str
    filing_type: str
    issue_type: str
    issue_description: str
    recall_query: str
    recalled_memories: list[MemoryRecord]
    risk_assessment: RiskAssessment
    agent_response: str
    llm_used: bool
    llm_model: str | None
    llm_status_note: str | None = None
    disclaimer: str = DOMAIN_DISCLAIMER
    trace: dict[str, Any] | None = None
    extra: dict[str, Any] = field(default_factory=dict)


class GSTComplianceAgent:
    """Stateful GST compliance assistant backed by Hindsight memory and Groq LLM."""

    def __init__(
        self,
        memory_manager: HindsightMemoryManager,
        llm_service: GroqLLMService,
        risk_analyzer: GSTRiskAnalyzer | None = None,
    ) -> None:
        self.memory = memory_manager
        self.llm = llm_service
        self.risk_analyzer = risk_analyzer or GSTRiskAnalyzer()

    @staticmethod
    def build_recall_query(
        client: dict[str, Any],
        filing_period: str,
        filing_type: str,
        issue_type: str,
        issue_description: str,
    ) -> str:
        """Construct a focused semantic + entity + temporal recall query for Hindsight."""
        return (
            f"{client['business_name']} {filing_type} {filing_period} {issue_type}: "
            f"{issue_description}. Prior occurrences, supplier delays, root causes, "
            "corrective actions, and whether past resolutions succeeded or failed."
        )

    def _build_deterministic_fallback_narrative(
        self,
        client: dict[str, Any],
        filing_period: str,
        filing_type: str,
        issue_type: str,
        recalled_memories: list[MemoryRecord],
        risk: RiskAssessment,
        llm_reason: str,
    ) -> str:
        """Honest deterministic summary used ONLY when Groq LLM is unavailable.

        Never fabricates memories—summarizes strictly the actual Hindsight-recalled
        memories and deterministic risk assessment.
        """
        lines = [
            "### Compliance Finding",
            f"**{risk.classification}** (Risk Level: **{risk.risk_level}**) for "
            f"{client['business_name']} (`{filing_type}`, period `{filing_period}`, issue: `{issue_type}`).",
            "",
            "### Historical Memory Evidence (Retrieved from Hindsight)",
        ]
        if recalled_memories:
            for mem in recalled_memories:
                lines.append(
                    f"- **Period `{mem.filing_period}`** ({mem.issue_type}): {mem.root_cause} "
                    f"*Outcome:* {mem.resolution}"
                )
        else:
            lines.append("- No relevant prior issues retrieved from this client's Hindsight memory bank.")

        lines.extend(
            [
                "",
                "### Risk & Pattern Reasoning",
                risk.summary_reason,
                "",
                "### Recommended Next Actions (For CA Verification)",
            ]
        )
        if risk.failed_resolution_detected:
            lines.extend(
                [
                    "1. Escalate beyond the previously ineffective follow-up and institute a preventive control "
                    "(e.g., vendor payment/GST hold, ERP gate, or pre-filing reconciliation lock).",
                    "2. Reconcile current return data against supporting registers/GSTR-2B before finalizing.",
                    "3. Record the escalated action and outcome in Hindsight after verification.",
                ]
            )
        elif risk.is_recurring:
            lines.extend(
                [
                    "1. Cross-check the current period against the recurring root cause identified in prior filings.",
                    "2. Verify whether previous corrective actions were actually implemented.",
                    "3. Document the verification outcome for CA sign-off.",
                ]
            )
        else:
            lines.extend(
                [
                    "1. Treat as a new or isolated item; verify source invoices and return tables directly.",
                    "2. Record the resolution outcome in Hindsight once resolved so future periods have context.",
                ]
            )
        lines.append(f"\n> *Note: Groq LLM synthesis unavailable ({llm_reason}). Showing deterministic Hindsight-backed analysis.*")
        return "\n".join(lines)

    def analyze_new_filing(
        self,
        client: dict[str, Any],
        filing_period: str,
        filing_type: str,
        issue_type: str,
        issue_description: str,
        budget: str = "mid",
        max_tokens: int = 2048,
        store_observation: bool = False,
        recorded_date: str = "2026-12-16",
    ) -> AgentAnalysisResult:
        """Analyze a new filing submission by retrieving Hindsight memories first."""
        if not validate_filing_period(filing_period):
            raise ValueError(f"Invalid filing_period '{filing_period}'. Expected YYYY-MM format.")
        if not issue_description.strip():
            raise ValueError("Please provide an issue description or filing context to analyze.")

        client_id = client["client_id"]
        bank_id = self.memory.bank_id_for_client(client_id)
        recall_query = self.build_recall_query(
            client=client,
            filing_period=filing_period,
            filing_type=filing_type,
            issue_type=issue_type,
            issue_description=issue_description,
        )

        # Step 1: Retrieve relevant memories ONLY from this client's isolated Hindsight bank
        recalled_memories = self.memory.recall_relevant_memories(
            client_id=client_id,
            query=recall_query,
            budget=budget,
            max_tokens=max_tokens,
        )

        # Step 2: Deterministic pattern & failed-resolution risk assessment
        risk = self.risk_analyzer.analyze(
            new_issue_type=issue_type,
            new_description=issue_description,
            recalled_memories=recalled_memories,
        )

        # Step 3: Reasoning & recommendation via Groq LLM (if configured)
        user_prompt = build_analysis_user_prompt(
            client=client,
            filing_period=filing_period,
            filing_type=filing_type,
            issue_type=issue_type,
            issue_description=issue_description,
            recalled_memories=recalled_memories,
            risk=risk,
        )

        llm_used = False
        llm_status_note: str | None = None
        try:
            agent_response = self.llm.generate(
                system_prompt=GST_COMPLIANCE_SYSTEM_PROMPT,
                user_prompt=user_prompt,
            )
            llm_used = True
        except (LLMConfigurationError, LLMServiceError) as exc:
            llm_status_note = str(exc)
            agent_response = self._build_deterministic_fallback_narrative(
                client=client,
                filing_period=filing_period,
                filing_type=filing_type,
                issue_type=issue_type,
                recalled_memories=recalled_memories,
                risk=risk,
                llm_reason=llm_status_note,
            )

        # Optional: retain the newly observed filing event into Hindsight immediately
        if store_observation:
            new_record = {
                "filing_period": filing_period,
                "filing_type": filing_type,
                "status": "Under CA Review",
                "issue_type": issue_type if issue_type != "None" else None,
                "notice_type": None,
                "root_cause": issue_description.strip(),
                "resolution": f"Flagged by GST-Memory AI ({risk.classification}, Risk: {risk.risk_level}); pending CA verification.",
                "date": recorded_date,
            }
            self.memory.retain_filing_record(client, new_record)

        return AgentAnalysisResult(
            client_id=client_id,
            business_name=client["business_name"],
            bank_id=bank_id,
            filing_period=filing_period,
            filing_type=filing_type,
            issue_type=issue_type,
            issue_description=issue_description,
            recall_query=recall_query,
            recalled_memories=recalled_memories,
            risk_assessment=risk,
            agent_response=agent_response,
            llm_used=llm_used,
            llm_model=self.llm.model if llm_used else None,
            llm_status_note=llm_status_note,
            trace=self.memory.get_last_trace(),
        )

    def record_resolution_outcome(
        self,
        client: dict[str, Any],
        filing_period: str,
        filing_type: str,
        issue_type: str,
        outcome_summary: str,
        resolution_effective: bool,
        recorded_date: str = "2026-12-16",
        root_cause_note: str = "",
    ) -> dict[str, Any]:
        """Store CA verification outcome in Hindsight so future analyses adapt."""
        if not validate_filing_period(filing_period):
            raise ValueError(f"Invalid filing_period '{filing_period}'. Expected YYYY-MM format.")
        if not outcome_summary.strip():
            raise ValueError("Outcome summary cannot be empty.")

        return self.memory.retain_outcome_feedback(
            client=client,
            filing_period=filing_period,
            filing_type=filing_type,
            issue_type=issue_type,
            outcome_summary=outcome_summary.strip(),
            resolution_effective=resolution_effective,
            recorded_date=recorded_date,
            root_cause_note=root_cause_note.strip(),
        )
