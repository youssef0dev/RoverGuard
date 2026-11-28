"""Strict visual-inspection contract for RoverGuard's perception layer."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any, Mapping


FINDING_FIELDS = {
    "room",
    "summary",
    "observations",
    "anomaly_detected",
    "anomaly_type",
    "severity",
    "confidence",
    "evidence_views",
    "recommended_action",
}

ANOMALY_TYPES = (
    "NONE",
    "OBSTRUCTION",
    "FALLEN_OBJECT",
    "PERSON_DOWN",
    "FIRE_OR_SMOKE",
    "WATER_SPILL",
    "OPEN_ACCESS",
    "UNKNOWN",
)
SEVERITIES = ("INFO", "LOW", "MEDIUM", "HIGH")
EVIDENCE_VIEWS = ("FRONT", "RIGHT", "REAR", "LEFT", "OVERVIEW")
RECOMMENDED_ACTIONS = (
    "CONTINUE",
    "REINSPECT",
    "ALERT_OPERATOR",
    "RETURN_TO_BASE",
)


def visual_finding_json_schema(room_name: str) -> dict[str, Any]:
    """Return the JSON Schema enforced by Ollama structured outputs."""
    room = room_name.strip().upper()
    if not room:
        raise ValueError("Inspection room cannot be empty")
    return {
        "type": "object",
        "properties": {
            "room": {"type": "string", "enum": [room]},
            "summary": {"type": "string", "minLength": 1, "maxLength": 240},
            "observations": {
                "type": "array",
                "items": {"type": "string", "minLength": 1, "maxLength": 160},
                "minItems": 1,
                "maxItems": 12,
            },
            "anomaly_detected": {"type": "boolean"},
            "anomaly_type": {"type": "string", "enum": list(ANOMALY_TYPES)},
            "severity": {"type": "string", "enum": list(SEVERITIES)},
            "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
            "evidence_views": {
                "type": "array",
                "items": {"type": "string", "enum": list(EVIDENCE_VIEWS)},
                "minItems": 1,
                "maxItems": len(EVIDENCE_VIEWS),
                "uniqueItems": True,
            },
            "recommended_action": {
                "type": "string",
                "enum": list(RECOMMENDED_ACTIONS),
            },
        },
        "required": sorted(FINDING_FIELDS),
        "additionalProperties": False,
    }


@dataclass(frozen=True)
class VisualFinding:
    room: str
    summary: str
    observations: tuple[str, ...]
    anomaly_detected: bool
    anomaly_type: str
    severity: str
    confidence: float
    evidence_views: tuple[str, ...]
    recommended_action: str
    policy_adjustments: tuple[str, ...] = ()

    @classmethod
    def from_mapping(cls, payload: Mapping[str, Any]) -> "VisualFinding":
        unknown = set(payload) - FINDING_FIELDS
        missing = FINDING_FIELDS - set(payload)
        if unknown:
            raise ValueError(f"Unknown visual finding fields: {sorted(unknown)}")
        if missing:
            raise ValueError(f"Missing visual finding fields: {sorted(missing)}")

        room = payload["room"]
        summary = payload["summary"]
        observations = payload["observations"]
        anomaly_detected = payload["anomaly_detected"]
        anomaly_type = payload["anomaly_type"]
        severity = payload["severity"]
        confidence = payload["confidence"]
        evidence_views = payload["evidence_views"]
        recommended_action = payload["recommended_action"]

        if not isinstance(room, str) or not isinstance(summary, str):
            raise ValueError("room and summary must be strings")
        if not isinstance(observations, list) or not all(
            isinstance(item, str) for item in observations
        ):
            raise ValueError("observations must be a list of strings")
        if not isinstance(anomaly_detected, bool):
            raise ValueError("anomaly_detected must be a boolean")
        if not isinstance(anomaly_type, str) or not isinstance(severity, str):
            raise ValueError("anomaly_type and severity must be strings")
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
            raise ValueError("confidence must be a number")
        if not isinstance(evidence_views, list) or not all(
            isinstance(item, str) for item in evidence_views
        ):
            raise ValueError("evidence_views must be a list of strings")
        if not isinstance(recommended_action, str):
            raise ValueError("recommended_action must be a string")

        return cls(
            room=room,
            summary=summary,
            observations=tuple(observations),
            anomaly_detected=anomaly_detected,
            anomaly_type=anomaly_type,
            severity=severity,
            confidence=float(confidence),
            evidence_views=tuple(evidence_views),
            recommended_action=recommended_action,
        )

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["observations"] = list(self.observations)
        data["evidence_views"] = list(self.evidence_views)
        data["policy_adjustments"] = list(self.policy_adjustments)
        return data

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)
