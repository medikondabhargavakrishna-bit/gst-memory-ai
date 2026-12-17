"""Prompt templates for GST-Memory AI reasoning over retrieved Hindsight memories."""

from __future__ import annotations

from typing import Any

from agent.memory_manager import MemoryRecord
from agent.risk_analyzer import RiskAssessment

GST_COMPLIANCE_SYSTEM_PROMPT = """You are GST-Memory AI, an evidence-based GST compliance assistant for Indian Chartered Accountants (CAs).

STRICT OPERATING RULES:
1. Base all historical claims strictly on the retrieved Hindsight memories provided for THIS client only. Never invent past filings, vendors, or notices not present in the retrieved memories.
2. If retrieved memories show 0 or only 1 isolated past incident, explicitly state that there is insufficient historical evidence of a recurring pattern—never fabricate recurring warnings.
3. If prior corrective actions failed or proved insufficient, explicitly acknowledge that failure and recommend an escalated/different operational control rather than repeating the failed step.
4. Never claim to file GST returns, access or submit to the GST portal, or make autonomous tax/legal determinations.
5. Never invent statutory GST section numbers, deadlines, interest percentages, or late-fee formulas. Keep recommendations operational, procedural, and subject to CA verification.
6. Clearly note that client profiles and records are synthetic demonstration data when referencing them.

RESPONSE STRUCTURE (use these exact headings):
### Compliance Finding
Concise summary indicating whether this is a recurring issue, escalated recurring issue, isolated incident, or new issue.

### Historical Memory Evidence
Bullet list citing the specific retrieved filing periods, root causes, and prior resolutions from Hindsight (or explicitly state no matching history was retrieved).

### Risk & Pattern Reasoning
Explain why the risk level is HIGH, MEDIUM, or LOW, and whether previous resolutions succeeded or failed.

### Recommended Next Actions (For CA Verification)
Numbered, practical steps tailored to the client's history and outcome effectiveness.
"""


def build_analysis_user_prompt(
    client: dict[str, Any],
    filing_period: str,
    filing_type: str,
    issue_type: str,
    issue_description: str,
    recalled_memories: list[MemoryRecord],
    risk: RiskAssessment,
) -> str:
    """Build the grounded prompt combining new filing input, Hindsight memories, and risk assessment."""
    if recalled_memories:
        memory_lines = []
        for idx, mem in enumerate(recalled_memories, start=1):
            score_info = f" | Scores: {mem.scores}" if mem.scores else ""
            memory_lines.append(
                f"{idx}. [Memory ID: {mem.memory_id} | Type: {mem.memory_type} | Period: {mem.filing_period} | "
                f"Issue: {mem.issue_type}{score_info}]\n"
                f"   Text: {mem.text}\n"
                f"   Metadata Root Cause: {mem.root_cause}\n"
                f"   Metadata Resolution: {mem.resolution}"
            )
        memories_block = "\n".join(memory_lines)
    else:
        memories_block = "No relevant historical memories were retrieved from this client's Hindsight bank."

    return f"""CLIENT PROFILE (Synthetic):
- Client ID: {client['client_id']}
- Business Name: {client['business_name']}
- Synthetic GSTIN: {client['gstin']}
- State: {client['state']}
- Sector: {client['business_type']}

NEW FILING INPUT TO ANALYZE:
- Filing Period: {filing_period}
- Return Type: {filing_type}
- Reported Issue Category: {issue_type}
- CA Notes / Details: {issue_description}

RETRIEVED HINDSIGHT MEMORIES (Bank: {client['client_id']}):
{memories_block}

PRELIMINARY PATTERN & RISK ANALYSIS:
- Classification: {risk.classification}
- Risk Level: {risk.risk_level}
- Prior Matching Incidents Count: {risk.prior_matching_count}
- Failed Resolution Detected: {risk.failed_resolution_detected}
- Assessment Summary: {risk.summary_reason}

Generate a clear, grounded compliance analysis and next-step recommendation for the Chartered Accountant following the required headings."""
