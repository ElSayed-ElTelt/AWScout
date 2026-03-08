"""Shared data models and output schema helpers."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class ServiceResult:
    """Result container for a single service scan."""

    status: str  # "success" | "error" | "skipped"
    data: Any = None
    error_message: str | None = None

    def to_dict(self) -> dict:
        d: dict = {"status": self.status}
        if self.status == "success":
            d["data"] = self.data
        else:
            d["data"] = None
        if self.error_message:
            d["error_message"] = self.error_message
        return d


@dataclass
class ScanReport:
    """Top-level scan report written to disk."""

    account_id: str
    regions_scanned: list[str]
    services: dict[str, dict] = field(default_factory=dict)
    scan_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict:
        return {
            "scan_id": self.scan_id,
            "account_id": self.account_id,
            "timestamp": self.timestamp,
            "regions_scanned": self.regions_scanned,
            "services": self.services,
        }
