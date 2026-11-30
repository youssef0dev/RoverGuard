"""Safe AI mission planning for RoverGuard.

The AI layer may propose a mission, but it never sends motor commands.
"""

from .ollama_provider import OllamaProvider, OllamaProviderError
from .planner import CognitiveMissionPlanner
from .evidence_fusion import (
    EvidenceDecision,
    ResponseDecision,
    fuse_visual_findings,
)
from .schema import MissionPlan, mission_json_schema
from .validator import MissionValidationError, MissionValidator
from .vision_inspector import VisualInspector
from .vision_provider import OllamaVisionProvider, VisionProviderError
from .vision_schema import VisualFinding, visual_finding_json_schema
from .vision_validator import (
    VisualFindingValidationError,
    VisualFindingValidator,
)

__all__ = [
    "CognitiveMissionPlanner",
    "EvidenceDecision",
    "MissionPlan",
    "MissionValidationError",
    "MissionValidator",
    "OllamaProvider",
    "OllamaProviderError",
    "ResponseDecision",
    "mission_json_schema",
    "OllamaVisionProvider",
    "VisionProviderError",
    "VisualFinding",
    "VisualFindingValidationError",
    "VisualFindingValidator",
    "VisualInspector",
    "fuse_visual_findings",
    "visual_finding_json_schema",
]
