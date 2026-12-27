"""M4-05 provider readiness: explicit disabled configuration, no live dispatch.

Uses Biblr's existing Config, catalog and policy router. The report checks only
local configuration presence; neither a credential nor a candidate model is
proof of availability, quota, compatibility, price or authorization.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re

from vbp.config import Config
from vbp.multimodal.catalog import registry_from_config
from vbp.multimodal.contracts import Capability, CapabilityRequest, RouteMode
from vbp.multimodal.router import decide_route

# Only documented, conventional environment names; private aliases stay local.
# No chosen price, commercial rights, or enabled transport in this catalog.
UNSELECTED = "UNSELECTED"
CANDIDATES = {
    "gemini": ("gemini", None, "GEMINI_API_KEY", "gemini-3.8-flash", "direct"),
    "openrouter": ("openai_compat", "https://openrouter.ai/api/v1",
                   "OPENROUTER_API_KEY", UNSELECTED, "gateway"),
    "cloudflare": ("openai_compat", None, "CLOUDFLARE_API_TOKEN",
                   "@cf/openai/gpt-oss-20b", "direct"),
    "huggingface": ("openai_compat", "https://router.huggingface.co/v1",
                    "HF_TOKEN", UNSELECTED, "gateway"),
    "omnirouters": ("openai_compat", None, None, UNSELECTED, "unverified_gateway"),
    "groq": ("openai_compat", "https://api.groq.com/openai/v1",
             "GROQ_API_KEY", UNSELECTED, "direct"),
    "openai": ("openai_compat", "https://api.openai.com/v1",
               "OPENAI_API_KEY", UNSELECTED, "paid_reserve"),
    "json2video": (None, None, None, UNSELECTED, "composition_only"),
}


def candidate_config() -> Config:
    """Build disabled registry and transport definitions, never a live chain."""
    transports, providers = {}, {}
    for key, (kind, url, env, model, role) in CANDIDATES.items():
        video = role == "composition_only"
        providers[key] = {
            "provider_id": key, "model_id": model,
            "capabilities": [Capability.VIDEO_PRODUCTION.value if video else Capability.TEXT.value],
            "operations": ["compose_video" if video else "generate_script"],
            "enabled": False, "commercial_use": False,
            # Omission of price intentionally means UNKNOWN, never zero.
        }
        if kind is not None:
            transport = {"tipo": kind, "modelo": model, "enabled": False,
                         "require_api_key": True, "allow_zero_cost": False}
            if url is not None:
                transport["base_url"] = url
            if env is not None:
                transport["api_key_env"] = env
            transports[key] = transport
    return Config({
        "llm": {"cadeia": [], "provedores": transports},
        "multimodal": {"providers": providers},
    })


def cloudflare_base_url(account_id: str) -> str:
    """Build transport URL locally, only for a correctly shaped account ID.

    Shape does not prove account ownership, token permissions or eligibility.
    Do not include the resulting URL in exported reports or logs.
    """
    if not isinstance(account_id, str) or not re.fullmatch(r"[0-9a-fA-F]{32}", account_id.strip()):
        raise ValueError("Cloudflare account ID format invalid")
    return f"https://api.cloudflare.com/client/v4/accounts/{account_id.strip()}/ai/v1"


def _windows_user_value(name: str) -> str:
    """Read only the named Windows User variable, without modifying anything."""
    if os.name != "nt":
        return ""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ) as key:
            value, _ = winreg.QueryValueEx(key, name)
            return value.strip() if isinstance(value, str) else ""
    except OSError:
        return ""


def _file_values(path: Path | None, names: set[str]) -> dict[str, str]:
    """Read only selected names from an explicitly provided dotenv, not its source values in output."""
    if path is None:
        return {}
    values = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if "=" not in line or line.lstrip().startswith("#"):
            continue
        name, value = line.split("=", 1)
        if name.strip() in names:
            values.setdefault(name.strip(), value.strip().strip('"').strip("'"))
    return values


def _presence(name, config, dotenv):
    if not name:
        return {}, ""
    current = config.secret(name)
    user = _windows_user_value(name)
    file_value = dotenv.get(name, "")
    return {
        "process": bool(current), "windows_user": bool(user),
        "explicit_env_file": bool(file_value),
    }, current or user or file_value


def _request(capability, operation) -> CapabilityRequest:
    return CapabilityRequest(
        task_id="m4-05-readiness", capability=capability, operation=operation,
        editorial_profile_id="original-fiction-lab",
        mode=RouteMode.AUTOMATIC, idempotency_key=f"readiness-{operation}",
        currency="BRL", require_commercial_use=False,
        allow_verified_zero_cost=False,
    )


def readiness(*, env_file: Path | None = None, aliases: dict[str, str] | None = None) -> dict:
    """Return sanitized offline presence + existing route decisions, no secrets or network."""
    aliases = dict(aliases or {})
    if any(key not in CANDIDATES or not isinstance(name, str)
           or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]{0,127}", name)
           for key, name in aliases.items()):
        raise ValueError("invalid local credential alias")
    config = candidate_config()
    names = {key: aliases.get(key, data[2]) for key, data in CANDIDATES.items()}
    account_name = "CLOUDFLARE_ACCOUNT_ID"
    dotenv = _file_values(env_file, {name for name in names.values() if name} | {account_name})
    registry = registry_from_config(config)
    reports = []
    for key, (kind, url, _, model, role) in CANDIDATES.items():
        flags, _ = _presence(names[key], config, dotenv)
        entry = {
            "provider": key, "role": role,
            "credential": ("PRESENT" if any(flags.values()) else "NOT_LOCATED")
            if names[key] else "ALIAS_REQUIRED",
            "credential_locations": flags,
            "candidate_model": model if model != UNSELECTED else None,
            "transport": ("CONFIGURED_DISABLED" if kind is not None and (url or kind == "gemini")
                          else "LOCAL_ACCOUNT_REQUIRED" if key == "cloudflare"
                          else "ENDPOINT_UNVERIFIED" if kind is not None else "NOT_LLM"),
            "availability": "NOT_VERIFIED",
            "price": "UNKNOWN",
            "live_enabled": False,
        }
        if key == "cloudflare":
            account_flags, account = _presence(account_name, config, dotenv)
            entry["account_locations"] = account_flags
            try:
                cloudflare_base_url(account)
                entry["account_id_format"] = "PASS"
            except ValueError:
                entry["account_id_format"] = "FAIL" if account else "NOT_LOCATED"
        reports.append(entry)
    decisions = {}
    for cap, op in ((Capability.TEXT.value, "generate_script"),
                    (Capability.VIDEO_PRODUCTION.value, "compose_video")):
        result = decide_route(_request(cap, op), registry)
        decisions[op] = {"status": result.status.value, "reason": result.reason}
    return {
        "schema": "m4-05-provider-readiness-v1",
        "providers": reports, "route_decisions": decisions,
        "inference": "NOT_RUN", "live_requests_allowed": False,
        "paid_fallback_enabled": False, "cost_brl": 0,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, help="optional explicit local dotenv (read-only)")
    parser.add_argument("--credential-env", action="append", default=[], metavar="PROVIDER=ENV_NAME",
                        help="local env-name override; never use a credential value here")
    args = parser.parse_args(argv)
    try:
        aliases = {}
        for pair in args.credential_env:
            if "=" not in pair:
                raise ValueError("invalid local credential alias")
            provider, name = pair.split("=", 1)
            if provider in aliases:
                raise ValueError("duplicate local credential alias")
            aliases[provider] = name
        report = readiness(env_file=args.env_file, aliases=aliases)
    except (OSError, UnicodeError, ValueError):
        # Never emit the path, argument value, raw file contents or traceback.
        print(json.dumps({"status": "BLOCKED", "reason": "local_configuration_error",
                          "inference": "NOT_RUN", "live_requests_allowed": False}))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
