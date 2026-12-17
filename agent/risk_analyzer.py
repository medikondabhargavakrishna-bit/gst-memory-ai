"""Evidence-based GST recurring pattern and risk analyzer.

Analyzes Hindsight-retrieved memories alongside the new filing submission to:
1. Classify the situation as Recurring Problem, Failed-Resolution Escalation,
   New Issue, Isolated Historical Incident, or Clean History.
2. Never flag an issue as recurring based on a single occurrence.
3. Surface concrete historical evidence and failed prior resolutions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from agent.memory_manager import MemoryRecord

FAILURE_MARKERS = (
    "did not permanently resolve",
    "proved insufficient",
    "failed",
    "did not stop recurrence",
    "again",
    "unupdated",
)


@dataclass
class RiskAssessment:
    """Structured risk analysis derived from Hindsight-retrieved memories."""

    classification: str  # "Recurring Issue" | "Escalated Recurring Issue" | "New Issue" | "Isolated Historical Incident" | "Clean Baseline"
    risk_level: str  # "HIGH" | "MEDIUM" | "LOW"
    is_recurring: bool
    prior_matching_count: int
    failed_resolution_detected: bool
    failed_resolutions: list[str] = field(default_factory=list)
    previous_actions: list[str] = field(default_factory=list)
    repeated_root_causes: list[str] = field(default_factory=list)
    evidence_periods: list[str] = field(default_factory=list)
    summary_reason: str = ""


def _issue_matches(new_issue: str, new_description: str, mem: MemoryRecord) -> bool:
    """Check whether a retrieved memory is topically aligned with the new filing issue."""
    target_issue = new_issue.strip().lower()
    mem_issue = mem.issue_type.strip().lower()
    mem_text = mem.text.lower()
    desc_lower = new_description.lower()

    if mem_issue in {"no compliance issue", "none", ""}:
        return False

    if target_issue == mem_issue:
        return True

    # Related ITC / vendor GSTR-1 delay cluster
    itc_terms = ("itc", "gstr-2b", "vendor", "supplier", "gstr-1")
    if any(t in target_issue or t in desc_lower for t in ("itc", "gstr-2b", "vendor", "supplier")):
        if any(t in mem_issue or t in mem_text for t in itc_terms):
            return True

    # Keyword overlap for other issue categories
    category_keywords = {
        "e-way": ("e-way", "eway", "weighbridge", "vehicle", "dispatch"),
        "reverse charge": ("reverse charge", "rcm", "gta", "freight"),
        "hsn": ("hsn", "sac", "digit"),
        "gstin": ("gstin", "depot", "branch"),
        "late": ("late", "penalty", "challan", "cutoff", "deadline"),
    }
    for group_terms in category_keywords.values():
        if any(t in target_issue or t in desc_lower for t in group_terms):
            if any(t in mem_issue or t in mem_text for t in group_terms):
                return True

    return False


def _is_failed_resolution(mem: MemoryRecord) -> bool:
    """Detect whether a memory indicates a prior resolution did not hold."""
    if mem.metadata.get("resolution_effective") == "False" or "effective:false" in mem.tags:
        return True
    combined = f"{mem.resolution} {mem.text}".lower()
    return any(marker in combined for marker in FAILURE_MARKERS)


class GSTRiskAnalyzer:
    """Deterministic risk and recurrence analyzer over Hindsight-retrieved memories."""

    def analyze(
        self,
        new_issue_type: str,
        new_description: str,
        recalled_memories: list[MemoryRecord],
    ) -> RiskAssessment:
        """Assess recurrence, failed resolutions, and risk level from recalled memories."""
        matching_memories: list[MemoryRecord] = []
        outcome_failures: list[str] = []
        previous_actions: list[str] = []
        root_causes: list[str] = []
        periods: list[str] = []

        for mem in recalled_memories:
            if not _issue_matches(new_issue_type, new_description, mem):
                continue
            matching_memories.append(mem)
            period = mem.filing_period
            if period and period not in periods:
                periods.append(period)

            action = mem.resolution.strip()
            if action and action not in previous_actions and action != "No corrective action required.":
                previous_actions.append(action)

            cause = mem.root_cause.strip()
            if cause and cause not in root_causes:
                root_causes.append(cause)

            if _is_failed_resolution(mem):
                outcome_failures.append(f"[{period}] {action or mem.text}")

        match_count = len(matching_memories)
        # Distinct historical occurrences (count unique periods/documents so outcome + filing for same period don't double-count)
        unique_incident_keys = {
            (m.filing_period, m.issue_type)
            for m in matching_memories
            if m.metadata.get("memory_kind") != "outcome_feedback"
        }
        outcome_feedback_count = sum(
            1 for m in matching_memories if m.metadata.get("memory_kind") == "outcome_feedback"
        )
        effective_prior_incidents = max(len(unique_incident_keys), 1 if match_count > 0 else 0)
        failed_detected = len(outcome_failures) > 0

        # Never label recurring from a single historical occurrence unless an explicit failed outcome was also logged
        is_recurring = (effective_prior_incidents >= 2) or (
            effective_prior_incidents >= 1 and failed_detected and outcome_feedback_count >= 1 and match_count >= 2
        )

        if is_recurring and failed_detected:
            classification = "Escalated Recurring Issue"
            risk_level = "HIGH"
            summary = (
                f"Detected {effective_prior_incidents} prior related incident(s) across period(s) "
                f"{', '.join(periods) or 'history'}, and prior corrective action(s) failed to "
                "permanently resolve the root cause."
            )
        elif is_recurring:
            classification = "Recurring Issue"
            risk_level = "HIGH" if effective_prior_incidents >= 3 else "MEDIUM"
            summary = (
                f"Detected {effective_prior_incidents} prior related incident(s) across period(s) "
                f"{', '.join(periods) or 'history'}. Pattern indicates a repeating compliance risk."
            )
        elif effective_prior_incidents == 1:
            classification = "Isolated Historical Incident"
            risk_level = "MEDIUM" if new_issue_type and new_issue_type != "None" else "LOW"
            summary = (
                f"Only 1 prior related incident found (period {', '.join(periods) or 'unknown'}). "
                "Insufficient evidence to classify as a recurring problem."
            )
        else:
            classification = "New Issue" if new_issue_type and new_issue_type != "None" else "Clean Baseline"
            risk_level = "LOW"
            summary = (
                "No prior matching compliance incidents were retrieved from this client's Hindsight "
                "memory bank. Treating as an isolated/new event pending CA verification."
            )

        return RiskAssessment(
            classification=classification,
            risk_level=risk_level,
            is_recurring=is_recurring,
            prior_matching_count=effective_prior_incidents,
            failed_resolution_detected=failed_detected,
            failed_resolutions=outcome_failures,
            previous_actions=previous_actions,
            repeated_root_causes=root_causes,
            evidence_periods=periods,
            summary_reason=summary,
        )

    @staticmethod
    def analyze_client_patterns(client: dict[str, Any]) -> list[dict[str, Any]]:
        """Summarize historical recurring vs isolated patterns for a client's detail view."""
        history = client.get("filing_history", [])
        grouped: dict[str, list[dict[str, Any]]] = {}
        for rec in history:
            issue = rec.get("issue_type")
            if not issue:
                continue
            key = "ITC / Vendor GSTR-1 Delay" if ("ITC" in issue or "vendor" in issue.lower()) else issue
            grouped.setdefault(key, []).append(rec)

        patterns: list[dict[str, Any]] = []
        for pattern_name, records in grouped.items():
            count = len(records)
            status = "Recurring Pattern" if count >= 2 else "Isolated Incident"
            patterns.append(
                {
                    "pattern": pattern_name,
                    "occurrences": count,
                    "classification": status,
                    "periods": [r["filing_period"] for r in records],
                    "latest_root_cause": records[-1]["root_cause"],
                    "latest_resolution": records[-1]["resolution"],
                }
            )
        return patterns
