"""Verify DSS001 FLUX model access without dispatching inference or exposing secrets."""
from __future__ import annotations

import http.client
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vbp.config import load_config

MODEL = "@cf/black-forest-labs/flux-2-klein-4b"
HOST = "api.cloudflare.com"
MAX_RESPONSE = 1024 * 1024


def model_preflight(account, token, *, connection_factory=http.client.HTTPSConnection):
    """Use only the metadata GET endpoint; never follow redirects or call /ai/run."""
    if not isinstance(account, str) or not re.fullmatch(r"[a-fA-F0-9]{32}", account):
        return {"ok": False, "code": "invalid_account_id"}
    if (not isinstance(token, str) or not token or len(token) > 8192
            or any(not 33 <= ord(ch) <= 126 for ch in token)):
        return {"ok": False, "code": "invalid_token_format"}
    path = f"/client/v4/accounts/{account}/ai/models/search?" + urlencode(
        {"search": "flux-2-klein-4b", "per_page": 100})
    connection = None
    try:
        connection = connection_factory(HOST, timeout=20)
        connection.request("GET", path, headers={
            "Authorization": "Bearer " + token, "Accept": "application/json",
            "Accept-Encoding": "identity", "User-Agent": "Biblr-FLUX-Preflight/1.0",
        })
        response = connection.getresponse()
        status = response.status
        if status != 200:
            return {"ok": False, "code": "metadata_http_error", "http": status}
        raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            return {"ok": False, "code": "metadata_response_too_large"}
        data = json.loads(raw)
        items = data.get("result") if isinstance(data, dict) else None
        if not isinstance(items, list) or data.get("success") is not True:
            return {"ok": False, "code": "invalid_metadata_response"}
        available = any(isinstance(item, dict) and item.get("name") == MODEL
                        for item in items)
        return {"ok": available, "code": "model_reachable" if available else "model_not_found",
                "http": status, "model": MODEL}
    except (OSError, http.client.HTTPException, ValueError, TypeError):
        return {"ok": False, "code": "metadata_connection_or_response_error"}
    finally:
        if connection is not None:
            try:
                connection.close()
            except OSError:
                pass


def main():
    cfg = load_config()
    if cfg.get_path("imagens.provedor") != "cloudflare" or cfg.get_path("imagens.cloudflare_model") != MODEL:
        print(json.dumps({"ok": False, "code": "unexpected_image_provider_or_model"}))
        return 2
    account = cfg.secret(cfg.get_path("imagens.cloudflare_account_id_env", "CLOUDFLARE_ACCOUNT_ID"))
    token = cfg.secret(cfg.get_path("imagens.cloudflare_api_token_env", "CLOUDFLARE_API_TOKEN"))
    result = model_preflight(account, token)
    result.update({
        "inference_calls": 0,
        "commercial_use_enabled": cfg.get_path("multimodal.providers.cloudflare.commercial_use", False) is True,
        "daily_call_limit": cfg.get_path("imagens.cloudflare_max_calls_day"),
        "episode_call_limit": cfg.get_path("imagens.cloudflare_max_calls_episode"),
        "billing_plan_verified_by_api": False,
    })
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
