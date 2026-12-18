import io
import json
from urllib.error import HTTPError, URLError

import pytest

from vbp import cloudflare_authority as adapter
from vbp.voice_authority import (
    AuthorityError, CharonDispatch, DispatchDenied, DispatchTicket,
    CAPTURE_STREAM, CHARON_STREAM, GENESIS, Event,
)


class Response:
    def __init__(self, body, content_type="application/json", headers=None):
        self.body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.headers = {"Content-Type":content_type, **(headers or {})}
        self.offset = 0
        self.read_sizes = []
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, size=-1):
        self.read_sizes.append(size)
        if size is None or size < 0:
            size = len(self.body) - self.offset
        chunk = self.body[self.offset:self.offset + size]
        self.offset += len(chunk)
        return chunk


def request():
    return CharonDispatch(
        operation_id="DSS001-scene-001", pin="a"*64, reviewer="owner-reviewer",
        provider="gemini", voice="Charon", model="gemini-3.8-flash-tts",
        reference_sha256="b"*64, purpose="episode_narration",
        text="Texto aprovado", style="documentário",
    )


def test_snapshot_uses_app_token_and_maps_external_events(monkeypatch):
    seen = {}
    event = Event(1,GENESIS,"initialize","biblr-service",{"history_sha256":"c"*64})
    payload = {"sequence":1,"previous":GENESIS,"kind":"initialize","actor":"biblr-service",
               "payload":{"history_sha256":"c"*64},"digest":event.digest,"created_at":"2026-12-16T00:00:00Z"}
    def fake(req, timeout):
        seen.update(url=req.full_url,auth=req.get_header("Authorization"),
                    user_agent=req.get_header("User-agent"),timeout=timeout)
        return Response({"sequence":1,"head":event.digest,"events":[payload]})
    monkeypatch.setattr(adapter,"urlopen",fake)
    client = adapter.CloudflareVoiceAuthority("https://authority.example","app-secret","reviewer-secret")
    snapshot = client.snapshot(CAPTURE_STREAM)
    assert seen["url"] == "https://authority.example/v1/streams/capture/snapshot"
    assert seen["auth"] == "Bearer app-secret"
    assert seen["user_agent"] == "Biblr-VoiceAuthority/1.0"
    assert snapshot.head == event.digest
    assert snapshot.events[0].actor == "biblr-service"
    assert snapshot.events[0].digest == event.digest


@pytest.mark.parametrize(("stream","kind","expected_auth","expected_path"),[
    (CAPTURE_STREAM,"capture","Bearer app-secret","/v1/streams/capture/events"),
    (CHARON_STREAM,"approve","Bearer reviewer-secret","/v1/streams/charon/events"),
    (CHARON_STREAM,"denied","Bearer app-secret","/v1/streams/charon/events"),
])
def test_append_selects_credential_by_stream_and_event_role(monkeypatch,stream,kind,expected_auth,expected_path):
    seen = {}
    response = {"sequence":1,"previous":GENESIS,"kind":kind,"actor":"actor",
                "payload":{"pin":"a"*64},"digest":"d"*64,"created_at":"2026-12-16T00:00:00Z"}
    def fake(req, timeout):
        seen.update(url=req.full_url,auth=req.get_header("Authorization"),body=json.loads(req.data))
        return Response(response)
    monkeypatch.setattr(adapter,"urlopen",fake)
    client = adapter.CloudflareVoiceAuthority("https://authority.example","app-secret","reviewer-secret")
    event = client.append(stream,GENESIS,kind,{"pin":"a"*64})
    assert seen["url"].endswith(expected_path)
    assert seen["auth"] == expected_auth
    assert seen["body"]["expected_head"] == GENESIS
    assert event.kind == kind


def test_register_approval_sends_exact_bytes_as_base64(monkeypatch):
    seen = {}
    def fake(req, timeout):
        seen.update(url=req.full_url,auth=req.get_header("Authorization"),body=json.loads(req.data))
        return Response({"registered":True})
    monkeypatch.setattr(adapter,"urlopen",fake)
    client = adapter.CloudflareVoiceAuthority("https://authority.example","app-secret","reviewer-secret")
    result = client.register_charon_approval("a"*64,b'{"approval":true}',b"evidence")
    assert result["registered"] is True
    assert seen["auth"] == "Bearer reviewer-secret"
    assert seen["body"]["approval_b64"] == "eyJhcHByb3ZhbCI6dHJ1ZX0="
    assert seen["body"]["evidence_b64"] == "ZXZpZGVuY2U="


def test_ticket_and_dispatch_preserve_scoped_request(monkeypatch):
    seen = []
    def fake(req, timeout):
        seen.append((req.full_url,req.get_header("Authorization"),json.loads(req.data) if req.data else None,timeout))
        if req.full_url.endswith("/tickets"):
            return Response({"token":"one-use","scope_sha256":"c"*64,"expires_at":1797454830.0})
        return Response(b"RIFF" + b"\0"*4 + b"WAVE" + b"\0"*32,"audio/wav")
    monkeypatch.setattr(adapter,"urlopen",fake)
    client = adapter.CloudflareVoiceAuthority("https://authority.example","app-secret","reviewer-secret")
    ticket = client.issue_charon_dispatch(request())
    assert ticket == DispatchTicket("one-use","c"*64,1797454830.0)
    audio,mime = client.dispatch_charon(ticket,request())
    assert mime == "audio/wav"
    assert audio.startswith(b"RIFF")
    assert seen[0][1] == "Bearer app-secret"
    assert seen[0][2]["operation_id"] == "DSS001-scene-001"
    assert seen[1][2]["ticket"]["token"] == "one-use"
    assert seen[1][3] == 120


def test_dispatch_http_denial_and_uncertain_state_are_distinguished(monkeypatch):
    client = adapter.CloudflareVoiceAuthority("https://authority.example","app-secret","reviewer-secret")
    def denied(req, timeout):
        raise HTTPError(req.full_url,403,"Forbidden",{"X-Charon-Dispatch-State":"denied"},io.BytesIO(b'{"message":"revoked","dispatch_state":"denied"}'))
    monkeypatch.setattr(adapter,"urlopen",denied)
    with pytest.raises(DispatchDenied,match="revoked"):
        client.dispatch_charon(DispatchTicket("t","c"*64,1),request())
    def uncertain(req, timeout):
        raise HTTPError(req.full_url,502,"Bad Gateway",{"X-Charon-Dispatch-State":"uncertain"},io.BytesIO(b'{"message":"uncertain","dispatch_state":"uncertain"}'))
    monkeypatch.setattr(adapter,"urlopen",uncertain)
    with pytest.raises(adapter.DispatchUncertain,match="uncertain"):
        client.dispatch_charon(DispatchTicket("t","c"*64,1),request())


def test_transport_loss_after_dispatch_is_uncertain(monkeypatch):
    monkeypatch.setattr(adapter,"urlopen",lambda *args,**kwargs: (_ for _ in ()).throw(URLError("timeout")))
    client = adapter.CloudflareVoiceAuthority("https://authority.example","app-secret","reviewer-secret")
    with pytest.raises(adapter.DispatchUncertain):
        client.dispatch_charon(DispatchTicket("t","c"*64,1),request())


def test_environment_adapter_fails_closed_and_requires_https(monkeypatch):
    for key in ("BIBLR_VOICE_AUTHORITY_URL","BIBLR_VOICE_AUTHORITY_TOKEN","BIBLR_VOICE_REVIEWER_TOKEN"):
        monkeypatch.delenv(key,raising=False)
    with pytest.raises(AuthorityError,match="não configurada"):
        adapter.from_environment()
    monkeypatch.setenv("BIBLR_VOICE_AUTHORITY_URL","http://authority.example")
    monkeypatch.setenv("BIBLR_VOICE_AUTHORITY_TOKEN","app")
    with pytest.raises(AuthorityError,match="HTTPS"):
        adapter.from_environment()
    monkeypatch.setenv("BIBLR_VOICE_AUTHORITY_URL","https://authority.example")
    client = adapter.from_environment()
    assert client.base_url == "https://authority.example/"


def test_operation_status_reads_only_and_reports_uncertain(monkeypatch):
    seen = {}

    def fake(req, timeout):
        seen.update(
            method=req.get_method(),
            url=req.full_url,
            auth=req.get_header("Authorization"),
            timeout=timeout,
        )
        return Response({
            "operation_id": "DSS001-scene-001",
            "status": "UNCERTAIN",
            "failure_code": "provider_or_response_uncertain",
        })

    monkeypatch.setattr(adapter, "urlopen", fake)
    client = adapter.CloudflareVoiceAuthority(
        "https://authority.example", "app-secret", "reviewer-secret"
    )

    status = client.charon_operation_status("DSS001-scene-001")

    assert status == "UNCERTAIN"
    assert seen["method"] == "GET"
    assert seen["url"] == "https://authority.example/v1/charon/operations/DSS001-scene-001"
    assert seen["auth"] == "Bearer app-secret"
    assert seen["timeout"] == 20


@pytest.mark.parametrize("payload", [
    {"operation_id":"DSS001-scene-001","status":"UNKNOWN"},
    {"operation_id":"different-operation","status":"NOT_FOUND"},
    {"operation_id":"DSS001-scene-001"},
])
def test_operation_status_fails_closed_on_malformed_or_mismatched_response(monkeypatch,payload):
    monkeypatch.setattr(adapter,"urlopen",lambda *args,**kwargs: Response(payload))
    client = adapter.CloudflareVoiceAuthority(
        "https://authority.example", "app-secret", "reviewer-secret"
    )
    with pytest.raises(AuthorityError,match="operação|estado"):
        client.charon_operation_status("DSS001-scene-001")


def test_operation_status_returns_not_found_only_for_explicit_remote_state(monkeypatch):
    payload = {"operation_id":"DSS001-scene-001","status":"NOT_FOUND"}
    monkeypatch.setattr(adapter,"urlopen",lambda *args,**kwargs: Response(payload))
    client = adapter.CloudflareVoiceAuthority(
        "https://authority.example", "app-secret", "reviewer-secret"
    )
    assert client.charon_operation_status("DSS001-scene-001") is None


def test_cli_charon_status_reports_uncertain_without_dispatch(monkeypatch, capsys):
    from types import SimpleNamespace

    from vbp import cli
    from vbp import voice_authority

    class ReadOnlyAuthority:
        def charon_operation_status(self, operation_id):
            assert operation_id == "DSS001-scene-001"
            return "UNCERTAIN"

    monkeypatch.setattr(voice_authority, "get_authority", lambda: ReadOnlyAuthority())
    monkeypatch.setattr(cli, "load_config", lambda _path: SimpleNamespace())

    result = cli.main(["voice", "charon-status", "DSS001-scene-001"])

    output = json.loads(capsys.readouterr().out)
    assert result == 0
    assert output == {
        "operation_id": "DSS001-scene-001",
        "status": "UNCERTAIN",
        "automatic_retry": False,
    }


def test_audio_response_is_read_in_bounded_chunks_and_validates_length(monkeypatch):
    seen = {}
    audio = b"RIFF" + b"\\0" * 64

    def fake(req, timeout):
        response = Response(
            audio,
            "audio/wav",
            headers={"Content-Length": str(len(audio))},
        )
        seen["response"] = response
        return response

    monkeypatch.setattr(adapter, "urlopen", fake)
    client = adapter.CloudflareVoiceAuthority("https://authority.example", "app-secret")
    result, mime = client.dispatch_charon(
        DispatchTicket("one-use", request().scope_sha256, 1797454830.0),
        request(),
    )
    assert result == audio
    assert mime == "audio/wav"
    assert seen["response"].read_sizes
    assert all(0 < size <= 65_536 for size in seen["response"].read_sizes)


def test_audio_response_rejects_declared_oversize_before_reading(monkeypatch):
    seen = {}

    def fake(req, timeout):
        response = Response(b"", "audio/wav", headers={
            "Content-Length": str(adapter.MAX_CHARON_AUDIO_BYTES + 1)
        })
        seen["response"] = response
        return response

    monkeypatch.setattr(adapter, "urlopen", fake)
    client = adapter.CloudflareVoiceAuthority("https://authority.example", "app-secret")
    with pytest.raises(adapter.DispatchUncertain, match="excede o limite"):
        client.dispatch_charon(
            DispatchTicket("one-use", request().scope_sha256, 1797454830.0),
            request(),
        )
    assert seen["response"].read_sizes == []


def test_audio_response_rejects_stream_over_limit_without_unbounded_read(monkeypatch):
    class OversizedResponse:
        headers = {"Content-Type": "audio/wav"}
        def __init__(self):
            self.remaining = adapter.MAX_CHARON_AUDIO_BYTES + 1
            self.max_requested = 0
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self, size):
            self.max_requested = max(self.max_requested, size)
            amount = min(size, self.remaining)
            self.remaining -= amount
            return b"x" * amount

    response = OversizedResponse()
    monkeypatch.setattr(adapter, "urlopen", lambda *args, **kwargs: response)
    client = adapter.CloudflareVoiceAuthority("https://authority.example", "app-secret")
    with pytest.raises(adapter.DispatchUncertain, match="excedeu o limite"):
        client.dispatch_charon(
            DispatchTicket("one-use", request().scope_sha256, 1797454830.0),
            request(),
        )
    assert response.max_requested <= 65_536
    assert response.remaining == 0
