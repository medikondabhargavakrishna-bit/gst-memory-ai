"""Dataset and client service validation tests."""

from __future__ import annotations

import re

from agent.risk_analyzer import GSTRiskAnalyzer
from services.client_service import ClientService
from services.gst_service import validate_gstin_format


def test_all_12_clients_load() -> None:
    service = ClientService()
    clients = service.get_all_clients()
    assert len(clients) == 12
    assert service.get_firm_overview()["total_clients"] == 12


def test_gstin_15_char_synthetic_structure() -> None:
    service = ClientService()
    for client in service.get_all_clients():
        gstin = client["gstin"]
        assert len(gstin) == 15
        assert validate_gstin_format(gstin), f"Invalid synthetic GSTIN: {gstin}"
        assert client.get("is_synthetic") is True


def test_filing_history_counts_and_date_consistency() -> None:
    service = ClientService()
    for client in service.get_all_clients():
        history = client["filing_history"]
        assert 4 <= len(history) <= 6
        for rec in history:
            assert re.match(r"^2026-(0[1-9]|1[0-2])$", rec["filing_period"])
            assert re.match(r"^2026-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$", rec["date"])
            assert rec["date"][:7] >= rec["filing_period"]
            assert rec["filing_type"] in {"GSTR-1", "GSTR-3B", "GSTR-9"}


def test_repeating_patterns_in_intended_clients_and_clean_contrast() -> None:
    service = ClientService()
    rows = {r["client_id"]: r for r in service.get_dashboard_rows()}

    # First 5 clients must show recurring patterns
    for cid in ("CLT-001", "CLT-002", "CLT-003", "CLT-004", "CLT-005"):
        assert rows[cid]["has_recurring_issues"] is True, f"{cid} should have recurring issues"
        patterns = GSTRiskAnalyzer.analyze_client_patterns(service.get_client(cid))
        assert any(p["classification"] == "Recurring Pattern" for p in patterns)

    # Remaining 7 clients must NOT be flagged as recurring
    for cid in ("CLT-006", "CLT-007", "CLT-008", "CLT-009", "CLT-010", "CLT-011", "CLT-012"):
        assert rows[cid]["has_recurring_issues"] is False, f"{cid} should NOT be flagged recurring"
        patterns = GSTRiskAnalyzer.analyze_client_patterns(service.get_client(cid))
        assert all(p["classification"] != "Recurring Pattern" for p in patterns)
