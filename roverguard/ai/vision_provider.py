"""Local Ollama vision client with image and structured-output support."""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping


class VisionProviderError(RuntimeError):
    """Raised when the local visual model cannot produce a valid response."""


@dataclass(frozen=True)
class OllamaVisionProvider:
    model: str = "qwen3-vl:4b"
    base_url: str = "http://127.0.0.1:11434"
    timeout_s: float = 300.0
    max_image_bytes: int = 20 * 1024 * 1024

    def __post_init__(self) -> None:
        configured = os.environ.get("OLLAMA_HOST", self.base_url).strip()
        if not configured.startswith(("http://", "https://")):
            configured = f"http://{configured}"
        object.__setattr__(self, "base_url", configured.rstrip("/"))

    def analyze_image(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        image_path: Path,
        json_schema: Mapping[str, Any],
    ) -> Mapping[str, Any]:
        source = Path(image_path)
        try:
            image_bytes = source.read_bytes()
        except OSError as error:
            raise VisionProviderError(f"Cannot read inspection image: {source}") from error
        if not image_bytes:
            raise VisionProviderError("Inspection image is empty")
        if len(image_bytes) > self.max_image_bytes:
            raise VisionProviderError("Inspection image exceeds the 20 MiB limit")

        request_body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": user_prompt,
                    "images": [base64.b64encode(image_bytes).decode("ascii")],
                },
            ],
            "stream": False,
            "think": False,
            "format": json_schema,
            "options": {
                "temperature": 0,
                "num_ctx": 4096,
                "num_predict": 320,
            },
            "keep_alive": "10m",
        }
        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(request_body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
                response_payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise VisionProviderError(
                f"Ollama vision HTTP {error.code}: {detail[:300]}"
            ) from error
        except urllib.error.URLError as error:
            if isinstance(error.reason, (socket.timeout, TimeoutError)):
                raise VisionProviderError(
                    f"Vision model exceeded {self.timeout_s:.0f} seconds"
                ) from error
            raise VisionProviderError(
                f"Cannot reach Ollama vision endpoint at {self.base_url}: "
                f"{error.reason}"
            ) from error
        except (socket.timeout, TimeoutError) as error:
            raise VisionProviderError(
                f"Vision model exceeded {self.timeout_s:.0f} seconds"
            ) from error
        except json.JSONDecodeError as error:
            raise VisionProviderError("Ollama returned invalid API JSON") from error

        try:
            content = response_payload["message"]["content"]
            finding_payload = json.loads(content)
        except (KeyError, TypeError, json.JSONDecodeError) as error:
            raise VisionProviderError(
                "Vision model did not return one valid JSON finding"
            ) from error
        if not isinstance(finding_payload, dict):
            raise VisionProviderError("Vision finding must be one JSON object")
        return finding_payload
