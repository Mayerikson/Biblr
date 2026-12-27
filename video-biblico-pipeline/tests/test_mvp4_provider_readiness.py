"""Offline tests for lab configuration and reuse of the Biblr policy router."""
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from labs.mvp4.provider_readiness import candidate_config, cloudflare_base_url, main, readiness
from vbp.llm import LLMError, build_provider, build_providers
from vbp.multimodal.catalog import registry_from_config
from vbp.multimodal.contracts import AuthorizationGrant, CapabilityRequest, RouteMode
from vbp.multimodal.llm import GovernedLLMClient
from vbp.multimodal.dispatcher import DispatchBlocked
from vbp.multimodal.router import decide_route


def request():
    return CapabilityRequest(
        task_id="fixture", capability="text", operation="generate_script",
        editorial_profile_id="fixture", mode=RouteMode.AUTOMATIC,
        idempotency_key="fixture-1", currency="BRL", require_commercial_use=False,
        allow_verified_zero_cost=True,
    )


def quote(now, cost):
    return {"estimated_cost": str(cost), "currency": "BRL", "unit": "fixture",
            "source": "TEST ONLY", "verified_at": now.isoformat(),
            "valid_until": (now + timedelta(minutes=5)).isoformat()}


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.dict(os.environ, {}, clear=True))
        self.win = self.stack.enter_context(
            patch("labs.mvp4.provider_readiness._windows_user_value", return_value=""))
        self.stack.enter_context(patch("urllib.request.urlopen", side_effect=AssertionError("network")))
        self.stack.enter_context(patch("socket.create_connection", side_effect=AssertionError("network")))

    def test_catalog_all_eight_disabled_unknown_price(self):
        cfg = candidate_config()
        registry = registry_from_config(cfg)
        self.assertEqual(len(registry.all()), 8)
        self.assertTrue(all(not item.enabled and item.price is None for item in registry.all()))
        self.assertTrue(all(not item.commercial_use for item in registry.all()))
        self.assertEqual(build_providers(cfg), [])
        self.assertNotIn("json2video", cfg["llm"]["provedores"])
        for key in cfg["llm"]["provedores"]:
            with self.subTest(key=key), self.assertRaises(LLMError):
                build_provider(cfg, key)

    def test_router_and_governed_client_block_before_transport(self):
        cfg = candidate_config()
        registry = registry_from_config(cfg)
        result = decide_route(request(), registry)
        self.assertEqual(result.status.value, "BLOCKED")
        self.assertEqual(len(result.considered), 7)
        with patch("vbp.multimodal.llm.dispatch_authorized", side_effect=AssertionError("dispatch")):
            def forbidden(*args):
                raise AssertionError("transport")
            client = GovernedLLMClient(cfg, registry, None, None, None, None, provider_builder=forbidden)
            with self.assertRaises(DispatchBlocked):
                client.json(request(), "synthetic", temperature=0, stage="ROTEIRO")

    def test_presence_sanitized_locations_and_private_aliases(self):
        secrets = {"GEMINI_API_KEY": "fixture-gemini-value",
                   "CLOUDFLARE_ACCOUNT_ID": "a" * 32}
        self.win.side_effect = lambda name: "fixture-hf-value" if name == "HF_TOKEN" else ""
        with patch.dict(os.environ, secrets), tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / ".env"
            p.write_text("OPENROUTER_API_KEY=fixture-or-value\nPRIVATE_ALIAS=fixture-omni-value\n"
                         "CLOUDFLARE_API_TOKEN=fixture-cf-value\n", encoding="utf-8-sig")
            result = readiness(env_file=p, aliases={"omnirouters": "PRIVATE_ALIAS"})
            row = {x["provider"]: x for x in result["providers"]}
            self.assertEqual(row["gemini"]["credential"], "PRESENT")
            self.assertTrue(row["huggingface"]["credential_locations"]["windows_user"])
            self.assertTrue(row["openrouter"]["credential_locations"]["explicit_env_file"])
            self.assertTrue(row["omnirouters"]["credential_locations"]["explicit_env_file"])
            self.assertEqual(row["cloudflare"]["account_id_format"], "PASS")
            self.assertEqual(row["json2video"]["credential"], "ALIAS_REQUIRED")
            self.assertEqual(row["openai"]["role"], "paid_reserve")
            self.assertEqual(result["route_decisions"]["generate_script"]["status"], "BLOCKED")
            self.assertEqual(result["route_decisions"]["compose_video"]["status"], "BLOCKED")
            blob = json.dumps(result)
            for forbidden in (*secrets.values(), "fixture-hf-value", "fixture-or-value",
                              "fixture-omni-value", "fixture-cf-value", "PRIVATE_ALIAS",
                              str(p), "HF_TOKEN"):
                self.assertNotIn(forbidden, blob)
        self.assertFalse(result["paid_fallback_enabled"])
        self.assertFalse(result["live_requests_allowed"])

    def test_invalid_account_never_interpolated(self):
        for value in ("", "abc", "https://other.example/", "a"*31, "a"*32+"/"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                cloudflare_base_url(value)
        self.assertEqual(cloudflare_base_url("a"*32),
                         "https://api.cloudflare.com/client/v4/accounts/" + "a"*32 + "/ai/v1")
        with patch.dict(os.environ, {"CLOUDFLARE_ACCOUNT_ID": "not-an-account"}):
            result = readiness()
        cf = next(row for row in result["providers"] if row["provider"] == "cloudflare")
        self.assertEqual(cf["account_id_format"], "FAIL")
        self.assertNotIn("not-an-account", json.dumps(result))

    def test_known_adapters_build_with_fake_config_without_calling(self):
        # Synthetic fixture only: no actual entitlement, price quote or provider use.
        cfg = candidate_config()
        definitions = cfg["llm"]["provedores"]
        for key in ("gemini", "openrouter", "cloudflare", "huggingface", "groq", "openai"):
            settings = definitions[key]
            settings.update(enabled=True, modelo="fixture-model",
                            allow_zero_cost=key != "openai",
                            custo_por_1k_tokens_brl=0.01 if key == "openai" else 0)
            if key == "cloudflare":
                settings["base_url"] = cloudflare_base_url("a"*32)
            with patch.dict(os.environ, {settings["api_key_env"]: "fake-token"}):
                provider = build_provider(cfg, key)
                self.assertEqual((provider.name, provider.model), (key, "fixture-model"))
        self.assertNotIn("base_url", definitions["omnirouters"])
        with self.assertRaises(LLMError):
            build_provider(cfg, "omnirouters")

    def test_free_contingency_and_paid_reserve_policy_using_only_fixtures(self):
        now = datetime(2026, 12, 27, tzinfo=timezone.utc)
        cfg = candidate_config()
        defs = cfg["multimodal"]["providers"]
        for key, cost in (("gemini", 0), ("huggingface", 0), ("openai", Decimal("0.02"))):
            defs[key].update(enabled=True, model_id=f"fixture-{key}", price=quote(now, cost))
        defs["gemini"]["quality_score"] = 0.8
        defs["huggingface"]["quality_score"] = 0.7
        defs["openai"]["quality_score"] = 1.0
        # A ranked paid model cannot bypass missing grant; verified free alternative wins.
        selected = decide_route(request(), registry_from_config(cfg), now=now)
        self.assertEqual((selected.status.value, selected.provider_id), ("PASS", "gemini"))
        defs["gemini"]["enabled"] = False
        selected = decide_route(request(), registry_from_config(cfg), now=now)
        self.assertEqual((selected.status.value, selected.provider_id), ("PASS", "huggingface"))
        defs["huggingface"]["enabled"] = False
        selected = decide_route(request(), registry_from_config(cfg), now=now)
        self.assertEqual((selected.status.value, selected.provider_id), ("NEEDS_APPROVAL", "openai"))
        grant = AuthorizationGrant(
            grant_id="fixture-grant", provider_id="openai", model_id="fixture-openai",
            capability="text", operation="generate_script", max_cost=Decimal("0"),
            currency="BRL", approved_by="FIXTURE", approved_at=now,
            expires_at=now + timedelta(minutes=3),
        )
        selected = decide_route(request(), registry_from_config(cfg), now=now, grant=grant)
        self.assertEqual(selected.status.value, "NEEDS_APPROVAL")

    def test_cli_missing_file_or_alias_safe_failure(self):
        with patch("sys.stdout", new_callable=io.StringIO) as output:
            code = main(["--env-file", "/nonexistent-private-path"])
        self.assertEqual(code, 2)
        self.assertNotIn("nonexistent-private-path", output.getvalue())
        with patch("sys.stdout", new_callable=io.StringIO) as output:
            code = main(["--credential-env", "unknown=PRIVATE_NAME"])
        self.assertEqual(code, 2)
        self.assertNotIn("PRIVATE_NAME", output.getvalue())


if __name__ == "__main__":
    unittest.main()
