"""Bounded, one-shot REST transport for Cloudflare Workers AI FLUX.2 Klein.

No connection is opened at import time. The transport uses HTTPS only, a fixed
Cloudflare API host, multipart form data, bounded response reads and strict
Base64 validation before decoding. Tests inject a fake HTTPS connection.
"""
from __future__ import annotations

import base64
import binascii
import http.client
import json
import re
import secrets
from typing import Callable
from urllib.parse import quote

from .cloudflare_images import MAX_IMAGE_BYTES


API_HOST = "api.cloudflare.com"
API_PREFIX = "/client/v4/accounts/"
MAX_PROMPT_BYTES = 128 * 1024
MAX_API_TOKEN_BYTES = 8 * 1024
MAX_SEED_ABS = (1 << 63) - 1
MAX_RESPONSE_OVERHEAD = 64 * 1024
MAX_ENCODED_IMAGE_BYTES = 4 * ((MAX_IMAGE_BYTES + 2) // 3)
MAX_RESPONSE_BYTES = MAX_ENCODED_IMAGE_BYTES + MAX_RESPONSE_OVERHEAD
READ_CHUNK_BYTES = 64 * 1024
_MODEL_RE = re.compile(r"@cf/[a-z0-9-]+/[a-z0-9-]+\Z")
_ACCOUNT_RE = re.compile(r"[a-fA-F0-9]{32}\Z")
_BASE64_RE = re.compile(r"[A-Za-z0-9+/]*={0,2}\Z")


class CloudflareTransportError(RuntimeError):
    """Sanitized transport failure; never includes provider bodies or secrets."""


def _reject_duplicate_json_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _multipart_body(prompt: str, width: int, height: int, seed: int) -> tuple[bytes, str]:
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt is required")
    prompt_bytes = prompt.encode("utf-8")
    if len(prompt_bytes) > MAX_PROMPT_BYTES:
        raise ValueError("prompt exceeds the configured byte limit")
    for name, value in (("width", width), ("height", height), ("seed", seed)):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{name} must be an integer")
    if not 256 <= width <= 1920 or not 256 <= height <= 1920:
        raise ValueError("image dimensions must be within 256..1920")
    if width % 16 or height % 16:
        raise ValueError("image dimensions must be multiples of 16")
    if abs(seed) > MAX_SEED_ABS:
        raise ValueError("seed exceeds the signed 64-bit range")

    fields = (
        ("prompt", prompt_bytes),
        ("width", str(width).encode("ascii")),
        ("height", str(height).encode("ascii")),
        ("seed", str(seed).encode("ascii")),
    )
    while True:
        boundary = "----biblr-" + secrets.token_hex(16)
        marker = boundary.encode("ascii")
        if all(marker not in value for _, value in fields):
            break
    chunks = []
    for name, value in fields:
        chunks.extend((
            b"--" + marker + b"\r\n",
            f'Content-Disposition: form-data; name="{name}"\r\n'.encode("ascii"),
            b"\r\n",
            value,
            b"\r\n",
        ))
    chunks.append(b"--" + marker + b"--\r\n")
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def _decode_image_base64(value: object, *, max_bytes: int = MAX_IMAGE_BYTES) -> bytes:
    if not isinstance(value, str) or not value:
        raise CloudflareTransportError("Cloudflare response image field is invalid")
    # Check encoded size, alphabet and padding before allocating decoded bytes.
    max_encoded = 4 * ((max_bytes + 2) // 3)
    if len(value) > max_encoded or len(value) % 4:
        raise CloudflareTransportError("Cloudflare response image exceeds the byte limit")
    if _BASE64_RE.fullmatch(value) is None:
        raise CloudflareTransportError("Cloudflare response image is not valid Base64")
    padding = len(value) - len(value.rstrip("="))
    decoded_size = (len(value) // 4) * 3 - padding
    if decoded_size < 1 or decoded_size > max_bytes:
        raise CloudflareTransportError("Cloudflare response image exceeds the byte limit")
    try:
        decoded = base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        raise CloudflareTransportError("Cloudflare response image is not valid Base64") from None
    if len(decoded) != decoded_size or len(decoded) > max_bytes:
        raise CloudflareTransportError("Cloudflare response image length is invalid")
    return decoded


class CloudflareWorkersAITransport:
    """Callable transport compatible with CloudflareImageAdapter's transport contract.

    A call is made exactly once. Redirects are not followed, retries are not
    attempted, and response bodies are read in bounded chunks only.
    """

    def __init__(
        self,
        *,
        timeout: float = 45.0,
        max_image_bytes: int = MAX_IMAGE_BYTES,
        max_response_bytes: int = MAX_RESPONSE_BYTES,
        connection_factory: Callable[..., object] | None = None,
    ) -> None:
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
            raise ValueError("timeout must be a positive number")
        if isinstance(max_image_bytes, bool) or not isinstance(max_image_bytes, int) or max_image_bytes < 1:
            raise ValueError("max_image_bytes must be a positive integer")
        if max_image_bytes > MAX_IMAGE_BYTES:
            raise ValueError("max_image_bytes cannot exceed the hard image byte limit")
        if isinstance(max_response_bytes, bool) or not isinstance(max_response_bytes, int) or max_response_bytes < 1:
            raise ValueError("max_response_bytes must be a positive integer")
        if max_response_bytes > MAX_RESPONSE_BYTES:
            raise ValueError("max_response_bytes cannot exceed the hard response byte limit")
        self.timeout = float(timeout)
        self.max_image_bytes = max_image_bytes
        self.max_response_bytes = max_response_bytes
        self.connection_factory = connection_factory or http.client.HTTPSConnection

    def __call__(
        self,
        account_id: str,
        api_token: str,
        model_id: str,
        prompt: str,
        width: int,
        height: int,
        seed: int,
    ) -> bytes:
        if not isinstance(account_id, str) or _ACCOUNT_RE.fullmatch(account_id) is None:
            raise ValueError("account_id must be a 32-character hexadecimal Cloudflare account ID")
        if (
            not isinstance(api_token, str)
            or not api_token
            or len(api_token) > MAX_API_TOKEN_BYTES
            or any(ord(char) < 33 or ord(char) > 126 for char in api_token)
        ):
            raise ValueError("api_token must be a bounded, non-empty visible ASCII token")
        if not isinstance(model_id, str) or _MODEL_RE.fullmatch(model_id) is None:
            raise ValueError("model_id is not an allowed Cloudflare Workers AI model identifier")

        body, content_type = _multipart_body(prompt, width, height, seed)
        path = API_PREFIX + account_id + "/ai/run/" + quote(model_id, safe="@/-")
        headers = {
            "Authorization": "Bearer " + api_token,
            "Accept": "application/json",
            "Accept-Encoding": "identity",
            "Content-Type": content_type,
            "Content-Length": str(len(body)),
        }
        connection = None
        try:
            connection = self.connection_factory(API_HOST, timeout=self.timeout)
            connection.request("POST", path, body=body, headers=headers)
            response = connection.getresponse()
            status = getattr(response, "status", None)
            if isinstance(status, bool) or not isinstance(status, int):
                raise CloudflareTransportError("Cloudflare returned an invalid HTTP status")
            if not 200 <= status < 300:
                raise CloudflareTransportError(f"Cloudflare request failed with HTTP {status}")
            response_headers = getattr(response, "headers", {})
            content_type_header = response_headers.get("Content-Type", "")
            media_type = content_type_header.split(";", 1)[0].strip().lower()
            if media_type != "application/json":
                raise CloudflareTransportError("Cloudflare returned an unexpected content type")
            content_encoding = response_headers.get("Content-Encoding", "identity").strip().lower()
            if content_encoding not in ("", "identity"):
                raise CloudflareTransportError("Cloudflare returned an unsupported content encoding")
            declared_length = response_headers.get("Content-Length")
            if declared_length is not None:
                try:
                    length = int(declared_length)
                except (TypeError, ValueError):
                    raise CloudflareTransportError("Cloudflare returned an invalid content length") from None
                if length < 0 or length > self.max_response_bytes:
                    raise CloudflareTransportError("Cloudflare response exceeds the byte limit")
            response_body = bytearray()
            while True:
                remaining = self.max_response_bytes + 1 - len(response_body)
                if remaining <= 0:
                    raise CloudflareTransportError("Cloudflare response exceeds the byte limit")
                chunk = response.read(min(READ_CHUNK_BYTES, remaining))
                if not chunk:
                    break
                if not isinstance(chunk, bytes):
                    raise CloudflareTransportError("Cloudflare returned an invalid response stream")
                response_body.extend(chunk)
                if len(response_body) > self.max_response_bytes:
                    raise CloudflareTransportError("Cloudflare response exceeds the byte limit")
        except CloudflareTransportError:
            raise
        except Exception:
            # Do not chain third-party exceptions: they may contain request headers.
            raise CloudflareTransportError("Cloudflare request failed or timed out") from None
        finally:
            if connection is not None:
                try:
                    connection.close()
                except Exception:
                    pass

        try:
            payload = json.loads(
                bytes(response_body).decode("utf-8"),
                object_pairs_hook=_reject_duplicate_json_keys,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            raise CloudflareTransportError("Cloudflare returned malformed JSON") from None
        if not isinstance(payload, dict) or set(payload) - {"result", "success", "errors", "messages"}:
            raise CloudflareTransportError("Cloudflare response schema is invalid")
        if payload.get("success") is not True:
            raise CloudflareTransportError("Cloudflare inference was not successful")
        errors = payload.get("errors", [])
        messages = payload.get("messages", [])
        if not isinstance(errors, list) or errors or not isinstance(messages, list):
            raise CloudflareTransportError("Cloudflare response contains provider errors")
        result = payload.get("result")
        if not isinstance(result, dict) or set(result) != {"image"}:
            raise CloudflareTransportError("Cloudflare response result schema is invalid")
        return _decode_image_base64(result["image"], max_bytes=self.max_image_bytes)


__all__ = [
    "API_HOST",
    "CloudflareTransportError",
    "CloudflareWorkersAITransport",
    "MAX_ENCODED_IMAGE_BYTES",
    "MAX_RESPONSE_BYTES",
    "_decode_image_base64",
]
