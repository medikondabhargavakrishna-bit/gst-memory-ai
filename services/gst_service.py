"""GST domain validation, taxonomy, and memory formatting helpers."""

from __future__ import annotations

import re
from typing import Any

GSTIN_REGEX = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")

SUPPORTED_FILING_TYPES = ("GSTR-1", "GSTR-3B", "GSTR-9")

GST_ISSUE_TAXONOMY = (
    "ITC mismatch",
    "GSTIN mismatch on vendor invoice",
    "HSN code error",
    "E-way bill discrepancy",
    "Reverse charge mechanism error",
    "Late filing penalty",
    "Non-filing by vendor blocking buyer's ITC",
)

DOMAIN_DISCLAIMER = (
    "Compliance Decision-Support Notice: All client records, GSTINs, and notices in this "
    "workspace are synthetic demo data. GST-Memory AI does not file returns, connect to the "
    "GST portal, or provide binding statutory tax advice. Findings must be verified by a "
    "qualified Chartered Accountant against current GST law and portal records."
)


def validate_gstin_format(gstin: str) -> bool:
    """Return True if gstin matches the 15-character synthetic GSTIN structure."""
    return bool(gstin and GSTIN_REGEX.match(gstin.strip().upper()))


def validate_filing_period(period: str) -> bool:
    """Validate YYYY-MM filing period strings."""
    return bool(period and re.match(r"^[0-9]{4}-(0[1-9]|1[0-2])$", period.strip()))


def build_filing_memory_document(client: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
    """Format a filing record into a structured Hindsight retain item.

    Produces a rich natural-language memory unit plus document_id, metadata,
    tags, and ISO timestamp so Hindsight's TEMPR engine can extract entities,
    causes, outcomes, and temporal links per isolated client bank.
    """
    client_id = client["client_id"]
    business_name = client["business_name"]
    period = record["filing_period"]
    filing_type = record["filing_type"]
    status = record["status"]
    issue_type = record.get("issue_type") or "No compliance issue"
    notice_type = record.get("notice_type") or "None"
    root_cause = record.get("root_cause") or "Not specified"
    resolution = record.get("resolution") or "Not specified"
    filing_date = record.get("date") or f"{period}-20"

    content = (
        f"GST Filing Record for {business_name} (Client ID: {client_id}, Synthetic GSTIN: {client['gstin']}, "
        f"State: {client['state']}). "
        f"Filing Period: {period} | Return Type: {filing_type} | Filing Date: {filing_date} | Status: {status}. "
        f"Issue Observed: {issue_type}. Notice Reference: {notice_type}. "
        f"Identified Root Cause: {root_cause} "
        f"Corrective Action & Outcome: {resolution}"
    )

    doc_id = f"{client_id}_{period}_{filing_type}".replace(" ", "_")
    return {
        "content": content,
        "document_id": doc_id,
        "context": f"GST compliance history for {client_id} ({business_name}) period {period}",
        "timestamp": f"{filing_date}T09:00:00Z",
        "tags": [
            f"client:{client_id}",
            f"period:{period}",
            f"return:{filing_type}",
            f"issue:{issue_type}",
            "source:filing_history",
        ],
        "metadata": {
            "client_id": client_id,
            "business_name": business_name,
            "gstin": client["gstin"],
            "filing_period": period,
            "filing_type": filing_type,
            "status": status,
            "issue_type": issue_type,
            "notice_type": notice_type,
            "root_cause": root_cause,
            "resolution": resolution,
            "date": filing_date,
            "memory_kind": "historical_filing",
        },
    }


def build_outcome_memory_document(
    client: dict[str, Any],
    filing_period: str,
    filing_type: str,
    issue_type: str,
    outcome_summary: str,
    resolution_effective: bool,
    recorded_date: str,
    root_cause_note: str = "",
) -> dict[str, Any]:
    """Format a new CA interaction / resolution outcome into a Hindsight retain item."""
    client_id = client["client_id"]
    business_name = client["business_name"]
    effectiveness_label = "Resolved effectively" if resolution_effective else "Did NOT permanently resolve issue"

    content = (
        f"CA Resolution Outcome Update for {business_name} (Client ID: {client_id}). "
        f"Related Filing Period: {filing_period} | Return Type: {filing_type} | Issue: {issue_type}. "
        f"Outcome Status: {effectiveness_label}. "
        f"Root Cause Note: {root_cause_note or 'See historical context'}. "
        f"Outcome Details: {outcome_summary}"
    )

    doc_id = f"{client_id}_{filing_period}_{filing_type}_outcome_{recorded_date}".replace(" ", "_").replace(":", "-")
    return {
        "content": content,
        "document_id": doc_id,
        "context": f"CA resolution outcome feedback for {client_id} ({filing_period})",
        "timestamp": f"{recorded_date}T12:00:00Z",
        "tags": [
            f"client:{client_id}",
            f"period:{filing_period}",
            f"return:{filing_type}",
            f"issue:{issue_type}",
            f"effective:{str(resolution_effective).lower()}",
            "source:ca_outcome_feedback",
        ],
        "metadata": {
            "client_id": client_id,
            "business_name": business_name,
            "filing_period": filing_period,
            "filing_type": filing_type,
            "issue_type": issue_type,
            "resolution_effective": str(resolution_effective),
            "root_cause": root_cause_note,
            "resolution": outcome_summary,
            "date": recorded_date,
            "memory_kind": "outcome_feedback",
        },
    }
