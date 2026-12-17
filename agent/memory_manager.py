"""Persistent client-isolated memory layer powered by Hindsight by Vectorize.

Uses the official ``hindsight-client`` SDK (v1.3.2) to manage isolated per-client
memory banks, retain historical GST filings and CA resolution outcomes, recall
contextually relevant memories via TEMPR search, and inspect stored memory units.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from typing import Any

from hindsight_client import Hindsight

from services.gst_service import (
    build_filing_memory_document,
    build_outcome_memory_document,
)

logger = logging.getLogger(__name__)


class HindsightConfigurationError(RuntimeError):
    """Raised when Hindsight credentials or server connection are missing/invalid."""


class HindsightOperationError(RuntimeError):
    """Raised when a Hindsight API call fails."""


@dataclass
class MemoryRecord:
    """Normalized view of a memory returned by Hindsight recall or list_memories."""

    memory_id: str
    client_id: str
    bank_id: str
    text: str
    memory_type: str
    source: str  # "hindsight_recall" | "hindsight_list" | "hindsight_reflect"
    document_id: str | None = None
    context: str | None = None
    occurred_start: str | None = None
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    entities: list[Any] = field(default_factory=list)
    scores: dict[str, Any] | None = None

    @property
    def filing_period(self) -> str:
        if self.metadata and self.metadata.get("filing_period"):
            return str(self.metadata["filing_period"])
        for tag in self.tags:
            if tag.startswith("period:"):
                return tag.split(":", 1)[1]
        return "Extracted Fact"

    @property
    def issue_type(self) -> str:
        if self.metadata and self.metadata.get("issue_type"):
            return str(self.metadata["issue_type"])
        for tag in self.tags:
            if tag.startswith("issue:"):
                return tag.split(":", 1)[1]
        return "General Compliance"

    @property
    def root_cause(self) -> str:
        if self.metadata and self.metadata.get("root_cause"):
            return str(self.metadata["root_cause"])
        return self.text

    @property
    def resolution(self) -> str:
        if self.metadata and self.metadata.get("resolution"):
            return str(self.metadata["resolution"])
        return "See memory text"


class HindsightMemoryManager:
    """Manages per-client isolated memory banks in Hindsight by Vectorize."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        bank_prefix: str | None = None,
        timeout: float = 60.0,
        client_instance: Hindsight | None = None,
    ) -> None:
        self.base_url = (base_url or os.getenv("HINDSIGHT_BASE_URL") or "https://api.hindsight.vectorize.io").strip()
        raw_key = api_key if api_key is not None else os.getenv("HINDSIGHT_API_KEY")
        self.api_key = raw_key.strip() if raw_key and raw_key.strip() else None
        self.bank_prefix = (bank_prefix or os.getenv("HINDSIGHT_BANK_PREFIX") or "gst-memory-ai").strip().lower()
        self.timeout = timeout
        self._client = client_instance
        self._last_recall_trace: dict[str, Any] | None = None
        self._last_recalled_memories: dict[str, list[MemoryRecord]] = {}

    @property
    def is_cloud_url(self) -> bool:
        return "hindsight.vectorize.io" in self.base_url or "api.hindsight.ai" in self.base_url

    def is_configured(self) -> bool:
        """Check whether Hindsight configuration is plausible before calling API."""
        if self._client is not None:
            return True
        if self.is_cloud_url:
            return bool(self.api_key and self.api_key != "your_hindsight_api_key_here")
        return bool(self.base_url)

    def _get_client(self) -> Hindsight:
        if self._client is not None:
            return self._client
        if self.is_cloud_url and (not self.api_key or self.api_key == "your_hindsight_api_key_here"):
            raise HindsightConfigurationError(
                "HINDSIGHT_API_KEY is required when using Hindsight Cloud "
                f"({self.base_url}). Set HINDSIGHT_API_KEY in .env or switch HINDSIGHT_BASE_URL "
                "to a local Hindsight server (e.g. http://localhost:8888)."
            )
        self._client = Hindsight(
            base_url=self.base_url,
            api_key=self.api_key,
            timeout=self.timeout,
        )
        return self._client

    def bank_id_for_client(self, client_id: str) -> str:
        """Generate a deterministic, isolated Hindsight bank_id for a single client."""
        safe_id = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in client_id.strip().lower())
        return f"{self.bank_prefix}-{safe_id}"

    def check_connection(self) -> dict[str, Any]:
        """Verify live connectivity to the Hindsight server via get_version()."""
        try:
            hs = self._get_client()
            version_info = hs.get_version()
            version_str = getattr(version_info, "api_version", None) or getattr(version_info, "version", None) or str(version_info)
            return {
                "connected": True,
                "base_url": self.base_url,
                "version": version_str,
                "error": None,
            }
        except HindsightConfigurationError as exc:
            return {
                "connected": False,
                "base_url": self.base_url,
                "version": None,
                "error": str(exc),
            }
        except Exception as exc:
            logger.warning("Hindsight connection check failed: %s", exc)
            return {
                "connected": False,
                "base_url": self.base_url,
                "version": None,
                "error": f"Unable to reach Hindsight at {self.base_url}: {exc}",
            }

    def ensure_client_bank(self, client: dict[str, Any]) -> str:
        """Create or update the isolated Hindsight memory bank for a client."""
        hs = self._get_client()
        client_id = client["client_id"]
        bank_id = self.bank_id_for_client(client_id)
        mission = (
            f"Maintain isolated GST compliance memory for {client['business_name']} "
            f"(Client ID: {client_id}, Synthetic GSTIN: {client['gstin']}, State: {client['state']}). "
            "Track filing history, recurring root causes, supplier delays, notices, corrective actions, "
            "and whether past resolutions permanently succeeded or failed."
        )
        retain_mission = (
            "Extract GST return period, return type (GSTR-1/GSTR-3B/GSTR-9), compliance issue type, "
            "supplier or internal root cause, notice details, and resolution outcome effectiveness."
        )
        try:
            hs.create_bank(
                bank_id=bank_id,
                name=f"{client_id} - {client['business_name']}",
                mission=mission,
                retain_mission=retain_mission,
                enable_observations=True,
                enable_text_search=True,
                enable_temporal_retrieval=True,
                enable_graph_retrieval=True,
            )
            logger.info("Ensured Hindsight bank %s for client %s", bank_id, client_id)
            return bank_id
        except Exception as exc:
            raise HindsightOperationError(f"Failed to create/configure Hindsight bank {bank_id}: {exc}") from exc

    def retain_filing_record(self, client: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
        """Store a single GST filing record in the client's isolated Hindsight bank."""
        hs = self._get_client()
        bank_id = self.ensure_client_bank(client)
        doc = build_filing_memory_document(client, record)
        try:
            resp = hs.retain(
                bank_id=bank_id,
                content=doc["content"],
                timestamp=doc["timestamp"],
                context=doc["context"],
                document_id=doc["document_id"],
                metadata=doc["metadata"],
                tags=doc["tags"],
            )
            return {
                "success": bool(getattr(resp, "success", True)),
                "bank_id": bank_id,
                "document_id": doc["document_id"],
                "items_count": getattr(resp, "items_count", 1),
            }
        except Exception as exc:
            raise HindsightOperationError(
                f"Failed to retain filing record {doc['document_id']} in bank {bank_id}: {exc}"
            ) from exc

    def sync_client_history(self, client: dict[str, Any]) -> dict[str, Any]:
        """Retain all historical filing records for a client into its isolated Hindsight bank."""
        hs = self._get_client()
        bank_id = self.ensure_client_bank(client)
        history = client.get("filing_history", [])
        if not history:
            return {"success": True, "bank_id": bank_id, "items_count": 0}

        items = []
        for record in history:
            doc = build_filing_memory_document(client, record)
            items.append(
                {
                    "content": doc["content"],
                    "timestamp": doc["timestamp"],
                    "context": doc["context"],
                    "document_id": doc["document_id"],
                    "metadata": doc["metadata"],
                    "tags": doc["tags"],
                }
            )
        try:
            resp = hs.retain_batch(bank_id=bank_id, items=items)
            return {
                "success": bool(getattr(resp, "success", True)),
                "bank_id": bank_id,
                "items_count": getattr(resp, "items_count", len(items)),
            }
        except Exception as exc:
            raise HindsightOperationError(
                f"Failed to batch-retain history for {client['client_id']} in bank {bank_id}: {exc}"
            ) from exc

    def sync_all_clients(self, clients: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Sync all provided clients into their respective isolated Hindsight banks."""
        results = []
        for client in clients:
            results.append(self.sync_client_history(client))
        return results

    def retain_outcome_feedback(
        self,
        client: dict[str, Any],
        filing_period: str,
        filing_type: str,
        issue_type: str,
        outcome_summary: str,
        resolution_effective: bool,
        recorded_date: str,
        root_cause_note: str = "",
    ) -> dict[str, Any]:
        """Store a new CA resolution outcome so future recall learns from past effectiveness."""
        hs = self._get_client()
        bank_id = self.ensure_client_bank(client)
        doc = build_outcome_memory_document(
            client=client,
            filing_period=filing_period,
            filing_type=filing_type,
            issue_type=issue_type,
            outcome_summary=outcome_summary,
            resolution_effective=resolution_effective,
            recorded_date=recorded_date,
            root_cause_note=root_cause_note,
        )
        try:
            resp = hs.retain(
                bank_id=bank_id,
                content=doc["content"],
                timestamp=doc["timestamp"],
                context=doc["context"],
                document_id=doc["document_id"],
                metadata=doc["metadata"],
                tags=doc["tags"],
            )
            return {
                "success": bool(getattr(resp, "success", True)),
                "bank_id": bank_id,
                "document_id": doc["document_id"],
                "items_count": getattr(resp, "items_count", 1),
            }
        except Exception as exc:
            raise HindsightOperationError(
                f"Failed to retain outcome feedback in bank {bank_id}: {exc}"
            ) from exc

    def recall_relevant_memories(
        self,
        client_id: str,
        query: str,
        budget: str = "mid",
        max_tokens: int = 2048,
        types: list[str] | None = None,
    ) -> list[MemoryRecord]:
        """Retrieve relevant historical memories ONLY from the target client's bank."""
        hs = self._get_client()
        bank_id = self.bank_id_for_client(client_id)
        try:
            response = hs.recall(
                bank_id=bank_id,
                query=query,
                types=types,
                max_tokens=max_tokens,
                budget=budget,
                trace=True,
                include_entities=True,
            )
        except Exception as exc:
            raise HindsightOperationError(
                f"Hindsight recall failed for client {client_id} (bank {bank_id}): {exc}"
            ) from exc

        self._last_recall_trace = getattr(response, "trace", None)
        records: list[MemoryRecord] = []
        for item in getattr(response, "results", None) or []:
            meta = dict(getattr(item, "metadata", None) or {})
            # Enforce client isolation defensively on returned metadata too
            meta_cid = meta.get("client_id")
            if meta_cid and meta_cid != client_id:
                logger.warning(
                    "Filtered cross-client memory %s (expected %s, got %s)",
                    getattr(item, "id", "?"),
                    client_id,
                    meta_cid,
                )
                continue
            records.append(
                MemoryRecord(
                    memory_id=str(getattr(item, "id", "")),
                    client_id=client_id,
                    bank_id=bank_id,
                    text=str(getattr(item, "text", "")),
                    memory_type=str(getattr(item, "type", "world")),
                    source="hindsight_recall",
                    document_id=getattr(item, "document_id", None),
                    context=getattr(item, "context", None),
                    occurred_start=str(getattr(item, "occurred_start", "")) if getattr(item, "occurred_start", None) else None,
                    tags=list(getattr(item, "tags", None) or []),
                    metadata=meta,
                    entities=list(getattr(item, "entities", None) or []),
                    scores=getattr(item, "scores", None),
                )
            )
        self._last_recalled_memories[client_id] = records
        return records

    def list_stored_memories(self, client_id: str, limit: int = 100) -> list[MemoryRecord]:
        """List stored memory units from the client's isolated Hindsight bank."""
        hs = self._get_client()
        bank_id = self.bank_id_for_client(client_id)
        try:
            response = hs.list_memories(bank_id=bank_id, limit=limit)
        except Exception as exc:
            raise HindsightOperationError(
                f"Failed to list Hindsight memories for {client_id} (bank {bank_id}): {exc}"
            ) from exc

        records: list[MemoryRecord] = []
        for unit in getattr(response, "items", None) or []:
            meta = dict(getattr(unit, "metadata", None) or {})
            records.append(
                MemoryRecord(
                    memory_id=str(getattr(unit, "id", "")),
                    client_id=client_id,
                    bank_id=bank_id,
                    text=str(getattr(unit, "text", "")),
                    memory_type=str(getattr(unit, "fact_type", None) or getattr(unit, "type", "world")),
                    source="hindsight_list",
                    document_id=getattr(unit, "document_id", None),
                    context=getattr(unit, "context", None),
                    occurred_start=str(getattr(unit, "occurred_start", "")) if getattr(unit, "occurred_start", None) else None,
                    tags=list(getattr(unit, "tags", None) or []),
                    metadata=meta,
                    entities=list(getattr(unit, "entities", None) or []),
                    scores=None,
                )
            )
        return records

    def reflect_on_client(self, client_id: str, query: str, budget: str = "mid") -> dict[str, Any]:
        """Use Hindsight reflect() to synthesize a memory-backed reflection for a client."""
        hs = self._get_client()
        bank_id = self.bank_id_for_client(client_id)
        try:
            resp = hs.reflect(
                bank_id=bank_id,
                query=query,
                budget=budget,
                include_facts=True,
            )
            return {
                "bank_id": bank_id,
                "text": getattr(resp, "text", ""),
                "based_on": getattr(resp, "based_on", None),
                "trace": getattr(resp, "trace", None),
            }
        except Exception as exc:
            raise HindsightOperationError(
                f"Hindsight reflect failed for {client_id} (bank {bank_id}): {exc}"
            ) from exc

    def get_last_recalled(self, client_id: str) -> list[MemoryRecord]:
        """Return the memories retrieved during the most recent recall for client_id."""
        return list(self._last_recalled_memories.get(client_id, []))

    def get_last_trace(self) -> dict[str, Any] | None:
        """Return the Hindsight recall trace from the most recent recall call."""
        return self._last_recall_trace

    def delete_client_bank(self, client_id: str) -> None:
        """Delete a client's isolated Hindsight bank (useful for clean test/demo resets)."""
        hs = self._get_client()
        bank_id = self.bank_id_for_client(client_id)
        try:
            hs.delete_bank(bank_id=bank_id)
        except Exception as exc:
            raise HindsightOperationError(f"Failed to delete Hindsight bank {bank_id}: {exc}") from exc

    def close(self) -> None:
        """Close the underlying Hindsight client session if initialized."""
        if self._client is not None and hasattr(self._client, "close"):
            try:
                self._client.close()
            except Exception:
                pass
