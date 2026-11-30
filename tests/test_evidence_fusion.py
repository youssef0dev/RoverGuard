import unittest

from roverguard.ai.evidence_fusion import (
    ResponseDecision,
    fuse_visual_findings,
)
from roverguard.ai.vision_schema import VisualFinding


def finding(
    *,
    room="BEDROOM",
    anomaly=True,
    anomaly_type="PERSON_DOWN",
    confidence=0.90,
):
    return VisualFinding(
        room=room,
        summary="Deterministic test finding",
        observations=("Test observation",),
        anomaly_detected=anomaly,
        anomaly_type=anomaly_type,
        severity="LOW" if anomaly else "INFO",
        confidence=confidence,
        evidence_views=("OVERVIEW",),
        recommended_action="REINSPECT" if anomaly else "CONTINUE",
    )


class EvidenceFusionTests(unittest.TestCase):
    def test_empty_evidence_is_rejected(self):
        with self.assertRaises(ValueError):
            fuse_visual_findings([])

    def test_different_rooms_are_rejected(self):
        with self.assertRaises(ValueError):
            fuse_visual_findings(
                [finding(room="BEDROOM"), finding(room="KITCHEN")]
            )

    def test_one_anomaly_requires_reinspection(self):
        result = fuse_visual_findings([finding()])
        self.assertEqual(result.decision, ResponseDecision.REINSPECT)
        self.assertFalse(result.human_approval_required)

    def test_two_matching_anomalies_are_confirmed(self):
        result = fuse_visual_findings([finding(), finding(confidence=0.82)])
        self.assertEqual(result.decision, ResponseDecision.CONFIRMED)
        self.assertEqual(result.anomaly_type, "PERSON_DOWN")
        self.assertEqual(result.supporting_findings, 2)
        self.assertTrue(result.human_approval_required)

    def test_confident_clear_result_is_clear(self):
        result = fuse_visual_findings(
            [finding(anomaly=False, anomaly_type="NONE", confidence=0.93)]
        )
        self.assertEqual(result.decision, ResponseDecision.CLEAR)
        self.assertEqual(result.anomaly_type, "NONE")

    def test_low_confidence_clear_requires_reinspection(self):
        result = fuse_visual_findings(
            [finding(anomaly=False, anomaly_type="NONE", confidence=0.51)]
        )
        self.assertEqual(result.decision, ResponseDecision.REINSPECT)

    def test_conflicting_anomaly_types_require_human_review(self):
        result = fuse_visual_findings(
            [finding(), finding(anomaly_type="FALLEN_OBJECT")]
        )
        self.assertEqual(result.decision, ResponseDecision.HUMAN_REVIEW)
        self.assertTrue(result.human_approval_required)

    def test_clear_and_anomaly_conflict_requires_human_review(self):
        result = fuse_visual_findings(
            [finding(), finding(anomaly=False, anomaly_type="NONE")]
        )
        self.assertEqual(result.decision, ResponseDecision.HUMAN_REVIEW)

    def test_two_unknown_anomalies_require_human_review(self):
        result = fuse_visual_findings(
            [finding(anomaly_type="UNKNOWN"), finding(anomaly_type="UNKNOWN")]
        )
        self.assertEqual(result.decision, ResponseDecision.HUMAN_REVIEW)

    def test_decision_serializes_enum_and_reasons(self):
        payload = fuse_visual_findings([finding()]).to_dict()
        self.assertEqual(payload["decision"], "REINSPECT")
        self.assertIsInstance(payload["reasons"], list)


if __name__ == "__main__":
    unittest.main()
