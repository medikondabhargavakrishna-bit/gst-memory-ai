"""Tests for HindsightMemoryManager using real hindsight_client_api response models."""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from hindsight_client_api.models.list_memory_units_response import ListMemoryUnitsResponse
from hindsight_client_api.models.memory_unit_list_item import MemoryUnitListItem
from hindsight_client_api.models.recall_response import RecallResponse
from hindsight_client_api.models.recall_result import RecallResult
from hindsight_client_api.models.retain_response import RetainResponse
from hindsight_client_api.models.version_response import VersionResponse

from agent.memory_manager import (
    HindsightConfigurationError,
    HindsightMemoryManager,
    HindsightOperationError,
)
from services.client_service import ClientService


class StatefulFakeHindsightClient:
    """In-memory test double implementing the exact Hindsight SDK contract."""

    def __init__(self) -> None:
        self.banks: dict[str, dict[str, Any]] = {}
        self.memories_by_bank: dict[str, dict[str, dict[str, Any]]] = {}

    def get_version(self) -> VersionResponse:
        return VersionResponse(api_version="1.3.2-test", features={})

    def create_bank(self, bank_id: str, **kwargs: Any) -> dict[str, Any]:
        self.banks[bank_id] = {"bank_id": bank_id, **kwargs}
        self.memories_by_bank.setdefault(bank_id, {})
        return self.banks[bank_id]

    def retain(
        self,
        bank_id: str,
        content: str | list[dict[str, Any]],
        timestamp: Any = None,
        context: str | None = None,
        document_id: str | None = None,
        metadata: dict[str, str] | None = None,
        tags: list[str] | None = None,
        **kwargs: Any,
    ) -> RetainResponse:
        self.memories_by_bank.setdefault(bank_id, {})
        doc_key = document_id or str(uuid.uuid4())
        self.memories_by_bank[bank_id][doc_key] = {
            "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{bank_id}:{doc_key}")),
            "text": str(content),
            "context": context,
            "document_id": doc_key,
            "metadata": dict(metadata or {}),
            "tags": list(tags or []),
            "occurred_start": str(timestamp) if timestamp else None,
        }
        return RetainResponse(success=True, bank_id=bank_id, items_count=1, var_async=False)

    def retain_batch(
        self,
        bank_id: str,
        items: list[dict[str, Any]],
        **kwargs: Any,
    ) -> RetainResponse:
        for item in items:
            self.retain(
                bank_id=bank_id,
                content=item["content"],
                timestamp=item.get("timestamp"),
                context=item.get("context"),
                document_id=item.get("document_id"),
                metadata=item.get("metadata"),
                tags=item.get("tags"),
            )
        return RetainResponse(success=True, bank_id=bank_id, items_count=len(items), var_async=False)

    def recall(self, bank_id: str, query: str, **kwargs: Any) -> RecallResponse:
        bank_docs = self.memories_by_bank.get(bank_id, {})
        query_terms = [w.lower() for w in query.split() if len(w) > 2]
        scored: list[tuple[int, dict[str, Any]]] = []
        for doc in bank_docs.values():
            haystack = f"{doc['text']} {doc['metadata']}".lower()
            hits = sum(1 for term in query_terms if term in haystack)
            if hits > 0:
                scored.append((hits, doc))
        scored.sort(key=lambda pair: pair[0], reverse=True)

        results = [
            RecallResult(
                id=doc["id"],
                text=doc["text"],
                type="world",
                context=doc["context"],
                document_id=doc["document_id"],
                metadata=doc["metadata"],
                tags=doc["tags"],
                occurred_start=doc["occurred_start"],
            )
            for _, doc in scored
        ]
        return RecallResponse(results=results, trace={"bank_id": bank_id, "matched": len(results)})

    def list_memories(self, bank_id: str, limit: int = 100, **kwargs: Any) -> ListMemoryUnitsResponse:
        bank_docs = list(self.memories_by_bank.get(bank_id, {}).values())[:limit]
        units = [
            MemoryUnitListItem(
                id=doc["id"],
                text=doc["text"],
                context=doc["context"],
                var_date=doc["occurred_start"] or "2026-12-16T09:00:00Z",
                fact_type="world",
                document_id=doc["document_id"],
                metadata=doc["metadata"],
                tags=doc["tags"],
                occurred_start=doc["occurred_start"],
            )
            for doc in bank_docs
        ]
        return ListMemoryUnitsResponse(items=units, total=len(units), limit=limit, offset=0)

    def delete_bank(self, bank_id: str) -> None:
        self.banks.pop(bank_id, None)
        self.memories_by_bank.pop(bank_id, None)


class FailingHindsightClient:
    """Simulates an unreachable Hindsight service."""

    def get_version(self) -> Any:
        raise ConnectionError("Connection refused")

    def create_bank(self, **kwargs: Any) -> Any:
        raise ConnectionError("Connection refused")

    def recall(self, **kwargs: Any) -> Any:
        raise ConnectionError("Connection refused")


def test_memory_retain_recall_and_list() -> None:
    service = ClientService()
    client = service.get_client("CLT-001")
    manager = HindsightMemoryManager(client_instance=StatefulFakeHindsightClient())

    sync_res = manager.sync_client_history(client)
    assert sync_res["success"] is True
    assert sync_res["items_count"] == len(client["filing_history"])

    stored = manager.list_stored_memories("CLT-001")
    assert len(stored) == len(client["filing_history"])

    recalled = manager.recall_relevant_memories(
        client_id="CLT-001",
        query="ITC mismatch Deccan Copper Switchgear GSTR-1 late",
    )
    assert len(recalled) >= 2
    assert any("Deccan Copper" in m.text for m in recalled)


def test_client_memory_isolation() -> None:
    service = ClientService()
    clt_001 = service.get_client("CLT-001")
    clt_006 = service.get_client("CLT-006")
    manager = HindsightMemoryManager(client_instance=StatefulFakeHindsightClient())

    manager.sync_client_history(clt_001)
    manager.sync_client_history(clt_006)

    # Querying CLT-006 bank for CLT-001's private supplier must never return CLT-001 records
    recalled_for_006 = manager.recall_relevant_memories(
        client_id="CLT-006",
        query="Deccan Copper Switchgear Sri Lakshmi",
    )
    assert all(m.client_id == "CLT-006" for m in recalled_for_006)
    assert not any("Deccan Copper" in m.text for m in recalled_for_006)
    assert not any("Sri Lakshmi" in m.text for m in recalled_for_006)


def test_missing_credentials_and_unreachable_server_handled_gracefully() -> None:
    unconfigured = HindsightMemoryManager(
        base_url="https://api.hindsight.vectorize.io",
        api_key="",
    )
    assert unconfigured.is_configured() is False
    health = unconfigured.check_connection()
    assert health["connected"] is False
    assert "HINDSIGHT_API_KEY" in health["error"]

    with pytest.raises(HindsightConfigurationError):
        unconfigured.recall_relevant_memories("CLT-001", "ITC mismatch")

    offline_mgr = HindsightMemoryManager(client_instance=FailingHindsightClient())
    offline_health = offline_mgr.check_connection()
    assert offline_health["connected"] is False
    with pytest.raises(HindsightOperationError):
        offline_mgr.recall_relevant_memories("CLT-001", "ITC mismatch")
