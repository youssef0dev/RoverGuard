"""Deterministic fusion of repeated RoverGuard visual inspections.

The vision model provides observations.  This module owns the response
decision, so a model cannot confirm an incident or request a high-impact
action by itself.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
from enum import Enum
from statistics import fmean
from typing import Any, Iterable

from .vision_schema import VisualFinding


class ResponseDecision(str, Enum):
    """Closed set of decisions allowed after visual inspection."""

    CLEAR = "CLEAR"
    REINSPECT = "REINSPECT"
    CONFIRMED = "CONFIRMED"
    HUMAN_REVIEW = "HUMAN_REVIEW"


@dataclass(frozen=True)
class EvidenceDecision:
    """Auditable result produced from one or more validated findings."""

    room: str
    decision: ResponseDecision
    anomaly_type: str
    confidence: float
    supporting_findings: int
    total_findings: int
    human_approval_required: bool
    reasons: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["decision"] = self.decision.value
        data["reasons"] = list(self.reasons)
        return data


def _mean_confidence(findings: Iterable[VisualFinding]) -> float:
    values = [finding.confidence for finding in findings]
    return round(fmean(values), 4) if values else 0.0


def _decision(
    *,
    room: str,
    decision: ResponseDecision,
    anomaly_type: str,
    supporting: list[VisualFinding],
    total: int,
    reasons: tuple[str, ...],
) -> EvidenceDecision:
    return EvidenceDecision(
        room=room,
        decision=decision,
        anomaly_type=anomaly_type,
        confidence=_mean_confidence(supporting),
        supporting_findings=len(supporting),
        total_findings=total,
        human_approval_required=decision
        in {ResponseDecision.CONFIRMED, ResponseDecision.HUMAN_REVIEW},
        reasons=reasons,
    )


def fuse_visual_findings(
    findings: Iterable[VisualFinding],
    *,
    minimum_confidence: float = 0.75,
    required_agreement: int = 2,
) -> EvidenceDecision:
    """Fuse validated findings using conservative deterministic rules.

    One anomaly report can only request reinspection.  Confirmation requires
    at least ``required_agreement`` confident reports of the same typed
    anomaly.  Conflicting confident evidence is always sent to a human.
    """

    items = list(findings)
    if not items:
        raise ValueError("At least one visual finding is required")
    if not 0.0 <= minimum_confidence <= 1.0:
        raise ValueError("minimum_confidence must be between 0 and 1")
    if required_agreement < 2:
        raise ValueError("required_agreement must be at least 2")

    rooms = {finding.room.strip().upper() for finding in items}
    if len(rooms) != 1:
        raise ValueError("All visual findings must belong to the same room")
    room = rooms.pop()

    confident_clear = [
        finding
        for finding in items
        if not finding.anomaly_detected
        and finding.anomaly_type == "NONE"
        and finding.confidence >= minimum_confidence
    ]
    confident_typed_anomalies = [
        finding
        for finding in items
        if finding.anomaly_detected
        and finding.anomaly_type not in {"NONE", "UNKNOWN"}
        and finding.confidence >= minimum_confidence
    ]

    type_counts = Counter(
        finding.anomaly_type for finding in confident_typed_anomalies
    )

    if len(type_counts) > 1:
        return _decision(
            room=room,
            decision=ResponseDecision.HUMAN_REVIEW,
            anomaly_type="UNKNOWN",
            supporting=confident_typed_anomalies,
            total=len(items),
            reasons=("Confident inspections disagree on the anomaly type",),
        )

    if confident_typed_anomalies and confident_clear:
        return _decision(
            room=room,
            decision=ResponseDecision.HUMAN_REVIEW,
            anomaly_type=confident_typed_anomalies[0].anomaly_type,
            supporting=confident_typed_anomalies + confident_clear,
            total=len(items),
            reasons=("Confident clear and anomaly evidence conflict",),
        )

    if type_counts:
        anomaly_type, count = type_counts.most_common(1)[0]
        matching = [
            finding
            for finding in confident_typed_anomalies
            if finding.anomaly_type == anomaly_type
        ]
        if count >= required_agreement:
            return _decision(
                room=room,
                decision=ResponseDecision.CONFIRMED,
                anomaly_type=anomaly_type,
                supporting=matching,
                total=len(items),
                reasons=(
                    f"{count} confident inspections agree on {anomaly_type}",
                    "Human approval is required before any external action",
                ),
            )
        return _decision(
            room=room,
            decision=ResponseDecision.REINSPECT,
            anomaly_type=anomaly_type,
            supporting=matching,
            total=len(items),
            reasons=("A single anomaly report cannot confirm an incident",),
        )

    if len(confident_clear) == len(items):
        return _decision(
            room=room,
            decision=ResponseDecision.CLEAR,
            anomaly_type="NONE",
            supporting=confident_clear,
            total=len(items),
            reasons=("All available inspections are confidently clear",),
        )

    suspicious = [finding for finding in items if finding.anomaly_detected]
    if len(items) >= 2 and suspicious:
        return _decision(
            room=room,
            decision=ResponseDecision.HUMAN_REVIEW,
            anomaly_type="UNKNOWN",
            supporting=items,
            total=len(items),
            reasons=("Repeated evidence remains uncertain or untyped",),
        )

    return _decision(
        room=room,
        decision=ResponseDecision.REINSPECT,
        anomaly_type=suspicious[0].anomaly_type if suspicious else "NONE",
        supporting=items,
        total=len(items),
        reasons=("Evidence confidence is below the safe decision threshold",),
    )
