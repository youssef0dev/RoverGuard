"""Traceable audit files for approved visual inspection findings."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from .ai.vision_schema import VisualFinding


def save_inspection_audit(
    logs_directory: Path,
    *,
    model: str,
    image_path: Path,
    finding: VisualFinding,
) -> Path:
    """Persist model identity, image hash, and validated finding."""
    source = Path(image_path)
    image_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    logs_directory.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    safe_room = "".join(
        character if character.isalnum() else "_" for character in finding.room
    )
    path = logs_directory / (
        f"visual_inspection_{now:%Y%m%d_%H%M%S}_{safe_room}.json"
    )
    payload = {
        "schema_version": 1,
        "created_at_utc": now.isoformat(),
        "provider": "ollama-local",
        "model": model,
        "image_path": str(source.resolve()),
        "image_sha256": image_hash,
        "validation_status": "APPROVED",
        "finding": finding.to_dict(),
    }
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return path
