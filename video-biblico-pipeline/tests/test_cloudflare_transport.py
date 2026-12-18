import base64
import json

import pytest

from vbp.multimodal.cloudflare_transport import (
    API_HOST,
    CloudflareTransportError,
    CloudflareWorkersAITransport,
    MAX_IMAGE_BYTES,
    MAX_RESPONSE_BYTES,
    _decode_image_base64,
)


ACCOUNT = "a" * 32
TOKEN = "test-token-never-log"
MODEL = "@cf/black-forest-labs/flux-2-klein-4b"
PNG = b"\x89PNG\r\n\x1a\nfixture"


class FakeResponse:
    def __init__(self, body, *, status=200, content_type="application/json", content_length=None):
        self.status = status
        self.headers = {"Content-Type": content_type}
        if content_length is not None:
            self.headers["Content-Length"] = str(content_length)
        self._body = body
        self.read_sizes = []

    def read(self, size):
        assert isinstance(size, int) and size > 0
        self.read_sizes.append(size)
        result, self._body = self._body[:size], self._body[size:]
        return result


class FakeConnection:
    def __init__(self, response):
        self.response = response
        self.host = None
        self.timeout = None
        self.request_args = None
        self.closed = False

    def request(self, method, path, *, body, headers):
        self.request_args = (method, path, body, headers)

    def getresponse(self):
        return self.response

    def close(self):
        self.closed = True


def response_json(image, **extra):
    payload = {"result": {"image": base64.b64encode(image).decode("ascii")}, "success": True}
    payload.update(extra)
    return json.dumps(payload).encode("utf-8")


def make_transport(response, *, max_image_bytes=1024, max_response_bytes=4096):
    connection = FakeConnection(response)

    def factory(host, *, timeout):
        connection.host = host
        connection.timeout = timeout
        return connection

    return (
        CloudflareWorkersAITransport(
            timeout=3.5,
            max_image_bytes=max_image_bytes,
            max_response_bytes=max_response_bytes,
            connection_factory=factory,
        ),
        connection,
    )


def call(transport):
    return transport(ACCOUNT, TOKEN, MODEL, "A quiet biblical landscape", 1024, 576, 7)


def test_valid_response_decodes_image_and_sends_multipart_to_fixed_https_host():
    response = FakeResponse(response_json(PNG))
    transport, connection = make_transport(response)
    assert call(transport) == PNG
    assert connection.host == API_HOST
    assert connection.timeout == 3.5
    method, path, body, headers = connection.request_args
    assert method == "POST"
    assert path == f"/client/v4/accounts/{ACCOUNT}/ai/run/{MODEL}"
    assert headers["Authorization"] == f"Bearer {TOKEN}"
    assert headers["Content-Type"].startswith("multipart/form-data; boundary=")
    assert headers["Content-Length"] == str(len(body))
    assert b'name="prompt"' in body and b"A quiet biblical landscape" in body
    assert b'name="width"\r\n\r\n1024' in body
    assert b'name="height"\r\n\r\n576' in body
    assert b'name="seed"\r\n\r\n7' in body
    assert connection.closed


def test_oversized_chunked_response_is_stopped_at_limit_plus_one():
    response = FakeResponse(b"x" * 1000)
    transport, connection = make_transport(response, max_response_bytes=64)
    with pytest.raises(CloudflareTransportError, match="byte limit"):
        call(transport)
    assert sum(response.read_sizes) <= 65
    assert all(size <= 65 for size in response.read_sizes)
    assert connection.closed


def test_oversized_content_length_is_rejected_before_body_read():
    response = FakeResponse(b"", content_length=65)
    transport, _ = make_transport(response, max_response_bytes=64)
    with pytest.raises(CloudflareTransportError, match="byte limit"):
        call(transport)
    assert response.read_sizes == []


@pytest.mark.parametrize("body,match", [
    (b"{not-json", "malformed JSON"),
    (response_json(PNG, unexpected=True), "schema"),
    (json.dumps({"result": {"image": "aGVsbG8="}, "success": True, "errors": [{"code": 1}]}).encode(), "provider errors"),
    (b'{"result":{"image":"YQ==","image":"Yg=="},"success":true}', "malformed JSON"),
])
def test_invalid_json_or_provider_schema_is_rejected(body, match):
    transport, _ = make_transport(FakeResponse(body))
    with pytest.raises(CloudflareTransportError, match=match):
        call(transport)


def test_wrong_content_type_is_rejected():
    transport, _ = make_transport(FakeResponse(response_json(PNG), content_type="image/png"))
    with pytest.raises(CloudflareTransportError, match="content type"):
        call(transport)


def test_non_2xx_does_not_read_or_expose_provider_body_or_token():
    secret_body = TOKEN.encode()
    response = FakeResponse(secret_body, status=429, content_type="text/plain")
    transport, _ = make_transport(response)
    with pytest.raises(CloudflareTransportError) as error:
        call(transport)
    assert "429" in str(error.value)
    assert TOKEN not in str(error.value)
    assert response.read_sizes == []


def test_timeout_is_sanitized_and_never_retried():
    class TimeoutConnection(FakeConnection):
        def request(self, *args, **kwargs):
            raise TimeoutError(TOKEN)

    connection = TimeoutConnection(FakeResponse(b""))
    transport = CloudflareWorkersAITransport(
        connection_factory=lambda host, *, timeout: connection
    )
    with pytest.raises(CloudflareTransportError, match="timed out") as error:
        call(transport)
    assert TOKEN not in str(error.value)
    assert connection.closed


@pytest.mark.parametrize("value", [
    "!!!!", "aGVsbG8", "====", "YQ==AAAA", "YQ==\n",
])
def test_base64_invalid_alphabet_padding_or_shape_is_rejected(value):
    with pytest.raises(CloudflareTransportError):
        _decode_image_base64(value, max_bytes=64)


def test_base64_decoded_size_is_checked_before_decode(monkeypatch):
    import vbp.multimodal.cloudflare_transport as module

    def forbidden_decode(*args, **kwargs):
        raise AssertionError("decoder must not run for oversized input")

    monkeypatch.setattr(module.base64, "b64decode", forbidden_decode)
    oversized = base64.b64encode(b"x" * 65).decode("ascii")
    with pytest.raises(CloudflareTransportError, match="byte limit"):
        _decode_image_base64(oversized, max_bytes=64)


def test_request_identifiers_and_token_header_injection_are_rejected_before_connection():
    calls = []

    def factory(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("must not open connection")

    transport = CloudflareWorkersAITransport(connection_factory=factory)
    with pytest.raises(ValueError):
        transport("not-an-account-id", TOKEN, MODEL, "prompt", 1024, 576, 1)
    with pytest.raises(ValueError):
        transport(ACCOUNT, "token\r\nInjected: yes", MODEL, "prompt", 1024, 576, 1)
    with pytest.raises(ValueError):
        transport(ACCOUNT, TOKEN, "https://attacker.invalid/model", "prompt", 1024, 576, 1)
    with pytest.raises(ValueError, match="bounded"):
        transport(ACCOUNT, "t" * (8 * 1024 + 1), MODEL, "prompt", 1024, 576, 1)
    with pytest.raises(ValueError, match="64-bit"):
        transport(ACCOUNT, TOKEN, MODEL, "prompt", 1024, 576, 1 << 80)
    assert calls == []


def test_transport_configuration_cannot_raise_hard_payload_ceilings():
    with pytest.raises(ValueError, match="hard image byte limit"):
        CloudflareWorkersAITransport(max_image_bytes=MAX_IMAGE_BYTES + 1)
    with pytest.raises(ValueError, match="hard response byte limit"):
        CloudflareWorkersAITransport(max_response_bytes=MAX_RESPONSE_BYTES + 1)
