"""Read-only FLUX preflight: no credentials in diagnostics, no inference."""
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "flux_preflight", Path(__file__).resolve().parents[1] / "scripts" / "dss001-flux-preflight.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Response:
    def __init__(self, status, payload):
        self.status = status
        self.payload = payload

    def read(self, limit):
        return self.payload[:limit]


@pytest.mark.parametrize("status,payload,code", [
    (200, {"success": True, "result": [{"name": module.MODEL}]}, "model_reachable"),
    (200, {"success": True, "result": [{"name": "another-model"}]}, "model_not_found"),
    (403, {"error": "secret-token"}, "metadata_http_error"),
    (302, {}, "metadata_http_error"),
    (200, {"success": False}, "invalid_metadata_response"),
])
def test_only_metadata_get(status, payload, code):
    calls = []
    class Connection:
        def __init__(self, host, timeout):
            assert host == "api.cloudflare.com"
        def request(self, method, path, headers):
            calls.append((method, path))
            assert headers["Authorization"] == "Bearer secret-token"
        def getresponse(self):
            return Response(status, json.dumps(payload).encode())
        def close(self):
            pass
    result = module.model_preflight("a" * 32, "secret-token", connection_factory=Connection)
    assert result["code"] == code
    assert result["ok"] == (code == "model_reachable")
    assert "secret-token" not in json.dumps(result)
    assert len(calls) == 1
    assert calls[0][0] == "GET"
    assert "/ai/models/search?" in calls[0][1]
    assert "/ai/run/" not in calls[0][1]


def test_invalid_token_never_connects():
    def fail(*args, **kwargs):
        pytest.fail("network must not be opened")
    result = module.model_preflight("a" * 32, "Bearer bad-token", connection_factory=fail)
    assert result == {"ok": False, "code": "invalid_token_format"}
