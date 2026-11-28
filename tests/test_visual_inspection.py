import json
import tempfile
import unittest
from pathlib import Path

from roverguard.ai.vision_inspector import VisualInspector
from roverguard.ai.vision_schema import VisualFinding, visual_finding_json_schema
from roverguard.ai.vision_validator import (
    VisualFindingValidationError,
    VisualFindingValidator,
)
from roverguard.inspection_audit import save_inspection_audit


def valid_payload(**overrides):
    payload = {
        "room": "BEDROOM",
        "summary": "A person-shaped mannequin is lying on the floor.",
        "observations": ["A human-shaped figure is visible in the RIGHT view."],
        "anomaly_detected": True,
        "anomaly_type": "PERSON_DOWN",
        "severity": "HIGH",
        "confidence": 0.91,
        "evidence_views": ["RIGHT", "OVERVIEW"],
        "recommended_action": "ALERT_OPERATOR",
    }
    payload.update(overrides)
    return payload


class FakeVisionProvider:
    def __init__(self, payload):
        self.payload = payload
        self.call = None

    def analyze_image(self, **kwargs):
        self.call = kwargs
        return self.payload


class VisualInspectionTests(unittest.TestCase):
    def test_schema_is_bound_to_one_room(self):
        schema = visual_finding_json_schema("bedroom")
        self.assertEqual(schema["properties"]["room"]["enum"], ["BEDROOM"])
        self.assertFalse(schema["additionalProperties"])

    def test_inspector_uses_image_schema_and_validator(self):
        provider = FakeVisionProvider(valid_payload())
        inspector = VisualInspector(provider)
        finding = inspector.inspect("bedroom", Path("overview.png"))
        self.assertTrue(finding.anomaly_detected)
        self.assertEqual(finding.anomaly_type, "PERSON_DOWN")
        self.assertEqual(provider.call["image_path"], Path("overview.png"))
        self.assertIn("PERSON_DOWN", provider.call["system_prompt"])

    def test_conflicting_clear_flag_is_promoted_to_safe_anomaly(self):
        finding = VisualFinding.from_mapping(
            valid_payload(
                anomaly_detected=False,
                anomaly_type="PERSON_DOWN",
                severity="HIGH",
                recommended_action="ALERT_OPERATOR",
            )
        )
        normalized = VisualFindingValidator("BEDROOM").validate(finding)
        self.assertTrue(normalized.anomaly_detected)
        self.assertEqual(normalized.anomaly_type, "PERSON_DOWN")
        self.assertIn("PROMOTED_TO_ANOMALY", normalized.policy_adjustments)

    def test_anomaly_continue_is_normalized_to_reinspect(self):
        finding = VisualFinding.from_mapping(
            valid_payload(recommended_action="CONTINUE")
        )
        normalized = VisualFindingValidator("BEDROOM").validate(finding)
        self.assertEqual(normalized.recommended_action, "REINSPECT")
        self.assertIn(
            "CONTINUE_TO_REINSPECT",
            normalized.policy_adjustments,
        )

    def test_untyped_info_anomaly_becomes_unknown_low_reinspect(self):
        finding = VisualFinding.from_mapping(
            valid_payload(
                anomaly_type="NONE",
                severity="INFO",
                recommended_action="CONTINUE",
            )
        )
        normalized = VisualFindingValidator("BEDROOM").validate(finding)
        self.assertEqual(normalized.anomaly_type, "UNKNOWN")
        self.assertEqual(normalized.severity, "LOW")
        self.assertEqual(normalized.recommended_action, "REINSPECT")
        self.assertEqual(
            set(normalized.policy_adjustments),
            {
                "NONE_TO_UNKNOWN",
                "INFO_TO_LOW",
                "CONTINUE_TO_REINSPECT",
            },
        )

    def test_consistent_clear_finding_stays_clear(self):
        finding = VisualFinding.from_mapping(
            valid_payload(
                anomaly_detected=False,
                anomaly_type="NONE",
                severity="INFO",
                recommended_action="CONTINUE",
            )
        )
        normalized = VisualFindingValidator("BEDROOM").validate(finding)
        self.assertFalse(normalized.anomaly_detected)
        self.assertEqual(normalized.policy_adjustments, ())

    def test_wrong_room_is_rejected(self):
        finding = VisualFinding.from_mapping(valid_payload(room="KITCHEN"))
        with self.assertRaises(VisualFindingValidationError):
            VisualFindingValidator("BEDROOM").validate(finding)

    def test_audit_contains_image_hash_and_validated_finding(self):
        finding = VisualFindingValidator("BEDROOM").validate(
            VisualFinding.from_mapping(valid_payload())
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            image = root / "capture.png"
            image.write_bytes(b"camera-frame")
            audit = save_inspection_audit(
                root / "logs",
                model="vision-test",
                image_path=image,
                finding=finding,
            )
            payload = json.loads(audit.read_text(encoding="utf-8"))
        self.assertEqual(payload["model"], "vision-test")
        self.assertEqual(len(payload["image_sha256"]), 64)
        self.assertEqual(payload["finding"]["room"], "BEDROOM")


if __name__ == "__main__":
    unittest.main()
