import base64
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from roverguard.ai.vision_provider import OllamaVisionProvider, VisionProviderError


class FakeHttpResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class VisionProviderTests(unittest.TestCase):
    def test_image_is_base64_encoded_and_structured_response_is_parsed(self):
        finding = {"room": "KITCHEN"}
        api_payload = {"message": {"content": json.dumps(finding)}}
        provider = OllamaVisionProvider(model="vision-test")

        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "capture.png"
            image.write_bytes(b"fake-png")
            with patch(
                "urllib.request.urlopen",
                return_value=FakeHttpResponse(api_payload),
            ) as urlopen:
                result = provider.analyze_image(
                    system_prompt="system",
                    user_prompt="inspect",
                    image_path=image,
                    json_schema={"type": "object"},
                )

        self.assertEqual(result, finding)
        request = urlopen.call_args.args[0]
        body = json.loads(request.data.decode("utf-8"))
        encoded_image = body["messages"][1]["images"][0]
        self.assertEqual(base64.b64decode(encoded_image), b"fake-png")
        self.assertFalse(body["stream"])
        self.assertFalse(body["think"])
        self.assertEqual(body["format"], {"type": "object"})

    def test_missing_image_is_rejected_before_http_request(self):
        provider = OllamaVisionProvider(model="vision-test")
        with self.assertRaises(VisionProviderError):
            provider.analyze_image(
                system_prompt="system",
                user_prompt="inspect",
                image_path=Path("missing.png"),
                json_schema={"type": "object"},
            )

    def test_offline_server_has_clear_boundary_error(self):
        provider = OllamaVisionProvider(model="vision-test")
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "capture.png"
            image.write_bytes(b"fake-png")
            with patch(
                "urllib.request.urlopen",
                side_effect=urllib.error.URLError("offline"),
            ):
                with self.assertRaises(VisionProviderError):
                    provider.analyze_image(
                        system_prompt="system",
                        user_prompt="inspect",
                        image_path=image,
                        json_schema={"type": "object"},
                    )


if __name__ == "__main__":
    unittest.main()
