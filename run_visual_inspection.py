"""Analyze one existing RoverGuard 360-degree capture with local Ollama vision."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from roverguard.ai import (
    OllamaVisionProvider,
    VisionProviderError,
    VisualFindingValidationError,
    VisualInspector,
)
from roverguard.inspection_audit import save_inspection_audit


PROJECT_ROOT = Path(__file__).resolve().parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="RoverGuard v0.7 local visual inspection"
    )
    parser.add_argument("--room", required=True, help="Canonical room name")
    parser.add_argument("--image", required=True, help="360 overview PNG path")
    parser.add_argument("--model", default="qwen3-vl:2b-instruct")
    parser.add_argument(
        "--ollama-host",
        default="http://127.0.0.1:11434",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    image_path = Path(args.image)
    provider = OllamaVisionProvider(
        model=args.model,
        base_url=args.ollama_host,
    )
    inspector = VisualInspector(provider)
    try:
        finding = inspector.inspect(args.room, image_path)
    except (ValueError, VisionProviderError, VisualFindingValidationError) as error:
        print("VISUAL INSPECTION REJECTED:", error)
        raise SystemExit(2) from error

    audit_path = save_inspection_audit(
        PROJECT_ROOT / "logs",
        model=args.model,
        image_path=image_path,
        finding=finding,
    )
    print("VISUAL INSPECTION APPROVED")
    print(json.dumps(finding.to_dict(), indent=2, ensure_ascii=False))
    print("Audit:", audit_path)


if __name__ == "__main__":
    main()
