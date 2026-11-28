"""Deterministic visual-only scenarios for perception demonstrations."""

from __future__ import annotations

from dataclasses import dataclass


SCENARIO_NAMES = ("normal", "person-down")


@dataclass(frozen=True)
class ScenarioPrimitive:
    name: str
    geometry: str
    position: tuple[float, float, float]
    size: tuple[float, float, float]
    color_rgba: tuple[float, float, float, float]


def scenario_primitives(name: str) -> tuple[ScenarioPrimitive, ...]:
    """Return scene props. They are visual evidence, not navigation obstacles."""
    normalized = name.strip().lower()
    if normalized not in SCENARIO_NAMES:
        raise ValueError(
            f"Unknown scenario {name!r}; expected one of {', '.join(SCENARIO_NAMES)}"
        )
    if normalized == "normal":
        return ()

    # A deliberately simple mannequin lying in the bedroom. It is not a real
    # person and carries no medical ground truth; the visual agent may only
    # recommend that an operator reviews the scene.
    skin = (0.86, 0.64, 0.48, 1.0)
    shirt = (0.82, 0.12, 0.12, 1.0)
    trousers = (0.10, 0.18, 0.34, 1.0)
    return (
        ScenarioPrimitive(
            "MANNEQUIN_HEAD",
            "sphere",
            (4.18, 1.30, 0.11),
            (0.11, 0.11, 0.11),
            skin,
        ),
        ScenarioPrimitive(
            "MANNEQUIN_TORSO",
            "box",
            (4.50, 1.30, 0.09),
            (0.48, 0.24, 0.18),
            shirt,
        ),
        ScenarioPrimitive(
            "MANNEQUIN_LEFT_ARM",
            "box",
            (4.46, 1.08, 0.07),
            (0.38, 0.08, 0.10),
            skin,
        ),
        ScenarioPrimitive(
            "MANNEQUIN_RIGHT_ARM",
            "box",
            (4.46, 1.52, 0.07),
            (0.38, 0.08, 0.10),
            skin,
        ),
        ScenarioPrimitive(
            "MANNEQUIN_LEFT_LEG",
            "box",
            (4.87, 1.22, 0.07),
            (0.46, 0.09, 0.12),
            trousers,
        ),
        ScenarioPrimitive(
            "MANNEQUIN_RIGHT_LEG",
            "box",
            (4.87, 1.38, 0.07),
            (0.46, 0.09, 0.12),
            trousers,
        ),
    )


def create_scenario_props(pybullet, scenario_name: str) -> list[int]:
    """Create non-colliding props so planning remains deterministic."""
    ids: list[int] = []
    for primitive in scenario_primitives(scenario_name):
        if primitive.geometry == "box":
            half_extents = [value / 2.0 for value in primitive.size]
            visual = pybullet.createVisualShape(
                pybullet.GEOM_BOX,
                halfExtents=half_extents,
                rgbaColor=list(primitive.color_rgba),
            )
        elif primitive.geometry == "sphere":
            visual = pybullet.createVisualShape(
                pybullet.GEOM_SPHERE,
                radius=primitive.size[0],
                rgbaColor=list(primitive.color_rgba),
            )
        else:  # pragma: no cover - guarded by static scenario definitions
            raise ValueError(f"Unsupported primitive: {primitive.geometry}")
        ids.append(
            pybullet.createMultiBody(
                baseMass=0,
                baseVisualShapeIndex=visual,
                basePosition=list(primitive.position),
            )
        )
    return ids
