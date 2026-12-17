"""Client profile and compliance history data service."""

from __future__ import annotations

import json
import logging
from collections import Counter
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "synthetic_clients.json"


class ClientService:
    """Loads, queries, and summarizes synthetic SME GST client records."""

    def __init__(self, data_path: Path | str | None = None) -> None:
        self.data_path = Path(data_path) if data_path else DEFAULT_DATA_PATH
        self._payload = self._load_payload()
        self._clients: list[dict[str, Any]] = self._payload.get("clients", [])
        self._clients_by_id: dict[str, dict[str, Any]] = {
            c["client_id"]: c for c in self._clients
        }

    def _load_payload(self) -> dict[str, Any]:
        if not self.data_path.exists():
            raise FileNotFoundError(f"Synthetic client dataset not found at {self.data_path}")
        with self.data_path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict) or "clients" not in data:
            raise ValueError(f"Invalid dataset format in {self.data_path}")
        logger.info("Loaded %d synthetic clients from %s", len(data["clients"]), self.data_path)
        return data

    def reload(self) -> None:
        """Reload the client dataset from disk."""
        self._payload = self._load_payload()
        self._clients = self._payload.get("clients", [])
        self._clients_by_id = {c["client_id"]: c for c in self._clients}

    def get_all_clients(self) -> list[dict[str, Any]]:
        """Return all client dictionaries."""
        return list(self._clients)

    def get_client(self, client_id: str) -> dict[str, Any]:
        """Return a single client by client_id, raising KeyError if absent."""
        if client_id not in self._clients_by_id:
            raise KeyError(f"Unknown client_id: {client_id}")
        return self._clients_by_id[client_id]

    def get_client_by_name(self, business_name: str) -> dict[str, Any]:
        """Return a client matching business_name (case-insensitive)."""
        target = business_name.strip().lower()
        for client in self._clients:
            if client["business_name"].strip().lower() == target:
                return client
        raise KeyError(f"Unknown business_name: {business_name}")

    @staticmethod
    def summarize_client(client: dict[str, Any]) -> dict[str, Any]:
        """Compute summary metrics and recurring-issue indicators for a client."""
        history = client.get("filing_history", [])
        issues = [r for r in history if r.get("issue_type")]
        notices = [
            r for r in history
            if r.get("notice_type") and (
                "Notice" in r.get("status", "")
                or "Action Required" in r.get("status", "")
                or "Late" in r.get("status", "")
                or "Variance" in r.get("status", "")
            )
        ]

        issue_counts = Counter(r["issue_type"] for r in issues)
        # Recurring if same issue appears >= 2 times, or >= 2 ITC/vendor-delay issues
        itc_family_count = sum(
            count for issue_name, count in issue_counts.items()
            if "ITC" in issue_name or "vendor" in issue_name.lower()
        )
        recurring_issues = [
            issue_name for issue_name, count in issue_counts.items() if count >= 2
        ]
        if itc_family_count >= 2 and "ITC / Vendor Delay Cluster" not in recurring_issues:
            recurring_issues.append("ITC / Vendor Delay Cluster")

        has_recurring = len(recurring_issues) > 0
        if has_recurring:
            indicator = f"Recurring ({len(issues)} issues)"
        elif len(issues) == 1:
            indicator = "Isolated Incident (1)"
        else:
            indicator = "Clean History (0)"

        return {
            "client_id": client["client_id"],
            "business_name": client["business_name"],
            "gstin": client["gstin"],
            "state": client["state"],
            "business_type": client["business_type"],
            "annual_turnover_bracket": client["annual_turnover_bracket"],
            "filing_count": len(history),
            "issue_count": len(issues),
            "notice_count": len(notices),
            "has_recurring_issues": has_recurring,
            "recurring_indicator": indicator,
            "recurring_issue_types": recurring_issues,
        }

    def get_dashboard_rows(self) -> list[dict[str, Any]]:
        """Return summary rows for all clients."""
        return [self.summarize_client(c) for c in self._clients]

    def get_firm_overview(self) -> dict[str, Any]:
        """Compute aggregate metrics for the CA practice dashboard."""
        rows = self.get_dashboard_rows()
        total_records = sum(r["filing_count"] for r in rows)
        recurring_clients = [r for r in rows if r["has_recurring_issues"]]
        open_notices = sum(
            1
            for c in self._clients
            for rec in c.get("filing_history", [])
            if rec.get("notice_type") and rec.get("status") in {"Notice Received", "Action Required", "Late Filed"}
        )
        potential_risks = sum(r["issue_count"] for r in recurring_clients)
        return {
            "total_clients": len(rows),
            "total_filing_records": total_records,
            "clients_with_recurring_issues": len(recurring_clients),
            "open_historical_notices": open_notices,
            "potential_recurring_risks": potential_risks,
        }
