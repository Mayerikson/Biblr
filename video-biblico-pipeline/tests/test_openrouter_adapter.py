import pytest

from vbp.budget import Budget
from vbp.config import load_config
from vbp.llm import (
    FakeProvider, LLMClient, LLMError, OpenAICompat, Provider,
    build_provider, build_providers,
)
from vbp.obs import Observer
from vbp.state import State


def _cfg(tmp_path, overrides):
    return load_config(path=tmp_path / "missing.toml", overrides=overrides)


def _openrouter(enabled=False, **extra):
    return {
        "enabled": enabled,
        "tipo": "openai_compat",
        "base_url": "https://openrouter.ai/api/v1",
        "modelo": "vendor/model-tested",
        "api_key_env": "OPENROUTER_API_KEY",
        "require_api_key": True,
        **extra,
    }


def test_disabled_openrouter_is_skipped_even_when_named_in_chain(tmp_path):
    cfg = _cfg(tmp_path, {"llm": {
        "cadeia": ["openrouter"],
        "provedores": {"openrouter": _openrouter(enabled=False)},
    }})
    assert build_providers(cfg) == []


def test_enabled_openrouter_without_price_is_not_treated_as_free(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-only-key")
    cfg = _cfg(tmp_path, {"llm": {
        "cadeia": ["openrouter"],
        "provedores": {"openrouter": _openrouter(enabled=True)},
    }})
    with pytest.raises(LLMError, match="preço por 1k tokens não configurado"):
        build_providers(cfg)


def test_openrouter_requires_api_key_and_verified_cost_before_build(tmp_path, monkeypatch):
    monkeypatch.setattr("vbp.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    settings = _openrouter(enabled=True, custo_por_1k_tokens_brl=0.02)
    cfg = _cfg(tmp_path, {"llm": {
        "cadeia": ["openrouter"], "provedores": {"openrouter": settings},
    }})
    with pytest.raises(LLMError, match="OPENROUTER_API_KEY"):
        build_providers(cfg)

    monkeypatch.setenv("OPENROUTER_API_KEY", "test-only-key")
    provider = build_provider(cfg, "openrouter")
    assert isinstance(provider, OpenAICompat)
    assert provider.base_url == "https://openrouter.ai/api/v1"
    assert provider.model == "vendor/model-tested"
    assert provider.api_key == "test-only-key"


def test_build_provider_selects_provider_without_using_fallback_chain(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-only-key")
    cfg = _cfg(tmp_path, {
        "llm": {
            "cadeia": ["local"],
            "provedores": {
                "openrouter": _openrouter(enabled=True, custo_por_1k_tokens_brl=0.02),
            },
        }
    })
    provider = build_provider(cfg, "openrouter")
    assert provider.name == "openrouter"


class _BrokenProvider(Provider):
    def __init__(self):
        self.name = "broken"
        self.model = "broken-model"
        self.cost_per_1k = 0.0

    def complete(self, prompt, temperature):
        raise LLMError("synthetic provider failure")


def _client(tmp_path, providers, *, allow_fallback):
    state = State(tmp_path / "state.sqlite3")
    obs = Observer(tmp_path / "runs", echo=False)
    return LLMClient(providers, state, obs, Budget(), allow_fallback=allow_fallback), obs


def test_governed_client_does_not_fall_back_after_selected_provider_fails(tmp_path):
    fallback_calls = []
    fallback = FakeProvider(lambda prompt: fallback_calls.append(prompt) or '{"ok": true}', name="fallback")
    client, obs = _client(tmp_path, [_BrokenProvider(), fallback], allow_fallback=False)
    with pytest.raises(LLMError, match="todos os provedores falharam"):
        client.json("return JSON", temperature=0.0, stage="TEST")
    assert fallback_calls == []
    assert obs.metrics["fallbacks"] == 0


def test_legacy_client_keeps_existing_fallback_behavior_by_default(tmp_path):
    fallback_calls = []
    fallback = FakeProvider(lambda prompt: fallback_calls.append(prompt) or '{"ok": true}', name="fallback")
    client, obs = _client(tmp_path, [_BrokenProvider(), fallback], allow_fallback=True)
    data, metadata = client.json("return JSON", temperature=0.0, stage="TEST")
    assert data == {"ok": True}
    assert metadata["provider"] == "fallback"
    assert len(fallback_calls) == 1
    assert obs.metrics["fallbacks"] == 1



def test_zero_cost_requires_explicit_opt_in(tmp_path):
    cfg = _cfg(tmp_path, {"llm": {
        "cadeia": ["remote"],
        "provedores": {
            "remote": {
                "tipo": "openai_compat",
                "base_url": "https://provider.example/v1",
                "modelo": "model",
                "custo_por_1k_tokens_brl": 0.0,
            }
        },
    }})
    with pytest.raises(LLMError, match="custo zero exige allow_zero_cost=true"):
        build_providers(cfg)


def test_local_zero_cost_requires_and_accepts_explicit_opt_in(tmp_path):
    cfg = _cfg(tmp_path, {"llm": {
        "cadeia": ["local"],
        "provedores": {
            "local": {
                "tipo": "openai_compat",
                "base_url": "http://localhost:11434/v1",
                "modelo": "local-model",
                "custo_por_1k_tokens_brl": 0.0,
                "allow_zero_cost": True,
            }
        },
    }})
    providers = build_providers(cfg)
    assert len(providers) == 1
    assert providers[0].cost_per_1k == 0.0



def test_legacy_localhost_zero_cost_config_remains_compatible(tmp_path):
    cfg = _cfg(tmp_path, {"llm": {
        "cadeia": ["local"],
        "provedores": {
            "local": {
                "tipo": "openai_compat",
                "base_url": "http://localhost:11434/v1",
                "modelo": "legacy-local-model",
                "custo_por_1k_tokens_brl": 0.0,
            }
        },
    }})
    providers = build_providers(cfg)
    assert len(providers) == 1
    assert providers[0].name == "local"
