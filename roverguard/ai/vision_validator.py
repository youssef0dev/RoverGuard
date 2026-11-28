"""Deterministic policy gate for visual-model findings."""

from __future__ import annotations

from dataclasses import dataclass

from .vision_schema import (
    ANOMALY_TYPES,
    EVIDENCE_VIEWS,
    RECOMMENDED_ACTIONS,
    SEVERITIES,
    VisualFinding,
)


class VisualFindingValidationError(ValueError):
    """Raised when a visual finding cannot be made safe deterministically."""


@dataclass(frozen=True)
class VisualFindingValidator:
    expected_room: str

    def validate(self, finding: VisualFinding) -> VisualFinding:
        expected = self.expected_room.strip().upper()
        room = finding.room.strip().upper()
        if room != expected:
            raise VisualFindingValidationError(
                f"Vision report room {room!r} does not match {expected!r}"
            )

        summary = finding.summary.strip()
        observations = tuple(item.strip() for item in finding.observations)
        if not summary or len(summary) > 240:
            raise VisualFindingValidationError("Invalid visual summary")
        if not observations or any(not item or len(item) > 160 for item in observations):
            raise VisualFindingValidationError("Invalid visual observations")
        if len(observations) > 12:
            raise VisualFindingValidationError("Too many visual observations")

        anomaly_type = finding.anomaly_type.strip().upper()
        severity = finding.severity.strip().upper()
        action = finding.recommended_action.strip().upper()
        views = tuple(item.strip().upper() for item in finding.evidence_views)

        if anomaly_type not in ANOMALY_TYPES:
            raise VisualFindingValidationError("Unknown anomaly type")
        if severity not in SEVERITIES:
            raise VisualFindingValidationError("Unknown severity")
        if action not in RECOMMENDED_ACTIONS:
            raise VisualFindingValidationError("Unknown recommended action")
        if not 0.0 <= finding.confidence <= 1.0:
            raise VisualFindingValidationError("Confidence must be between 0 and 1")
        if not views or len(set(views)) != len(views):
            raise VisualFindingValidationError("Evidence views must be unique")
        if any(view not in EVIDENCE_VIEWS for view in views):
            raise VisualFindingValidationError("Unknown evidence view")

        adjustments: list[str] = []
        suspicious_signal = (
            finding.anomaly_detected
            or anomaly_type != "NONE"
            or severity != "INFO"
            or action != "CONTINUE"
        )
        anomaly_detected = suspicious_signal

        # Small local models can contradict their own boolean flag. Never turn
        # that conflict into a false CLEAR result. Canonicalize only the policy
        # fields to the safest uncertain result; malformed evidence still fails.
        if suspicious_signal:
            if not finding.anomaly_detected:
                adjustments.append("PROMOTED_TO_ANOMALY")
            if anomaly_type == "NONE":
                anomaly_type = "UNKNOWN"
                adjustments.append("NONE_TO_UNKNOWN")
            if severity == "INFO":
                severity = "LOW"
                adjustments.append("INFO_TO_LOW")
            if action == "CONTINUE":
                action = "REINSPECT"
                adjustments.append("CONTINUE_TO_REINSPECT")
        else:
            anomaly_type = "NONE"
            severity = "INFO"
            action = "CONTINUE"

        return VisualFinding(
            room=room,
            summary=summary,
            observations=observations,
            anomaly_detected=anomaly_detected,
            anomaly_type=anomaly_type,
            severity=severity,
            confidence=finding.confidence,
            evidence_views=views,
            recommended_action=action,
            policy_adjustments=tuple(adjustments),
        )
