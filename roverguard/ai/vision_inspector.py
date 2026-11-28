"""Constrained visual inspection orchestration."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Protocol

from .vision_schema import VisualFinding, visual_finding_json_schema
from .vision_validator import VisualFindingValidator


class VisionProvider(Protocol):
    def analyze_image(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        image_path: Path,
        json_schema: Mapping[str, Any],
    ) -> Mapping[str, Any]: ...


class VisualInspector:
    def __init__(self, provider: VisionProvider) -> None:
        self.provider = provider

    def inspect(self, room_name: str, image_path: Path) -> VisualFinding:
        room = room_name.strip().upper()
        schema = visual_finding_json_schema(room)
        system_prompt = (
            "You are RoverGuard's visual perception layer. The supplied image is "
            "a 2x2 overview labelled FRONT, RIGHT, REAR, and LEFT from one room. "
            "Describe only visible evidence. Never invent an object, identity, "
            "injury, diagnosis, fire, or hazard. A person-shaped figure lying on "
            "the floor may be classified as PERSON_DOWN, but do not make a medical "
            "diagnosis. If evidence is unclear, use UNKNOWN, low confidence, and "
            "REINSPECT. You recommend a bounded operator action only; you never "
            "control navigation or motors. Return exactly one JSON object matching "
            "the supplied schema. For a clear room use anomaly_type NONE, severity "
            "INFO, and recommended_action CONTINUE. If anomaly_detected is true, "
            "anomaly_type must not be NONE, severity must not be INFO, and "
            "recommended_action must not be CONTINUE."
        )
        user_prompt = (
            f"Inspect room {room}. Check all four labelled views for blocked paths, "
            "fallen objects, a person-shaped figure down on the floor, smoke or "
            "fire, liquid spills, or unexpectedly open access."
        )
        payload = self.provider.analyze_image(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            image_path=Path(image_path),
            json_schema=schema,
        )
        finding = VisualFinding.from_mapping(payload)
        return VisualFindingValidator(room).validate(finding)
