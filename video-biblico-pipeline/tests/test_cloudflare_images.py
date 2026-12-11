"""Cloudflare Workers AI image-provider tests; no real API calls."""
import base64
import os

import pytest

from vbp import media
from vbp.obs import StageResult


def _board(n=1):
    return {"cenas": [
        {"id": i, "texto": "Cena", "plano": "wide", "seed": 100 + i,
         "prompt_imagem": f"documentary scene {i}", "referencias": []}
        for i in range(1, n + 1)
    ]}


def _cfg(cfg, tmp_path, calls=3, day=3):
    cfg["imagens"].update({
        "provedor": "cloudflare",
        "cloudflare_max_calls_episode": calls,
        "cloudflare_max_calls_day": day,
        "cloudflare_width": 1024,
        "cloudflare_height": 576,
    })
    cfg["geral"]["workspace"] = str(tmp_path / "workspace")
    return cfg


def test_cloudflare_dry_run_blocks_before_api(cfg, tmp_path, monkeypatch):
    _cfg(cfg, tmp_path)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "token")
    monkeypatch.setattr(media, "_cloudflare_generate",
                        lambda *a, **k: pytest.fail("API não deveria ser chamada"))
    with pytest.raises(StageResult, match="--images-live"):
        media.make_images(_board(), tmp_path / "EP1", cfg)
    assert not (cfg.workspace / "cloudflare-image-usage.json").exists()


def test_cloudflare_generation_uses_budget_and_cache(cfg, tmp_path, monkeypatch):
    _cfg(cfg, tmp_path)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "token")
    # Valid 1x1 JPEG
    jpeg = base64.b64decode(
        "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////"
        "wAALCAABAAEBAREA/8QAFQABAQAAAAAAAAAAAAAAAAAAAAb/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIQAxAAAAF//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABBQJ//8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAgBAwEBPwF//8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAgBAgEBPwF//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQAGPwJ//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPyF//9k="
    )
    calls = []
    monkeypatch.setattr(media, "_cloudflare_generate",
                        lambda *args, **kwargs: calls.append(args) or jpeg)
    episode = tmp_path / "EP1"
    result = media.make_images(_board(), episode, cfg, allow_paid=True)
    assert result["geradas"] == 1
    assert len(calls) == 1
    assert (episode / "imagens" / "cena_001.jpg").exists()
    cached = media.make_images(_board(), episode, cfg, allow_paid=True)
    assert cached["geradas"] == 0 and cached["reaproveitadas"] == 1
    assert len(calls) == 1


def test_cloudflare_episode_limit_prevents_any_request(cfg, tmp_path, monkeypatch):
    _cfg(cfg, tmp_path, calls=1, day=3)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "token")
    jpeg = base64.b64decode(
        "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////"
        "wAALCAABAAEBAREA/8QAFQABAQAAAAAAAAAAAAAAAAAAAAb/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIQAxAAAAF//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABBQJ//8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAgBAwEBPwF//8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAgBAgEBPwF//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQAGPwJ//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPyF//9k="
    )
    calls = []
    monkeypatch.setattr(media, "_cloudflare_generate",
                        lambda *a, **k: calls.append(1) or jpeg)
    with pytest.raises(StageResult, match="Lote Cloudflare concluído"):
        media.make_images(_board(2), tmp_path / "EP1", cfg, allow_paid=True)
    assert len(calls) == 1
    assert (tmp_path / "EP1" / "imagens" / "cena_001.jpg").exists()
    assert not (tmp_path / "EP1" / "imagens" / "cena_002.jpg").exists()


def test_cloudflare_daily_limit_prevents_any_request(cfg, tmp_path, monkeypatch):
    _cfg(cfg, tmp_path, calls=3, day=1)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "token")
    ledger = media._cloudflare_usage_path(cfg)
    media._write_cloudflare_daily_usage(ledger, 1)
    monkeypatch.setattr(media, "_cloudflare_generate",
                        lambda *a, **k: pytest.fail("API não deveria ser chamada"))
    with pytest.raises(StageResult, match="limite diário local"):
        media.make_images(_board(), tmp_path / "EP1", cfg, allow_paid=True)


def test_cloudflare_requires_both_credentials(cfg, tmp_path, monkeypatch):
    _cfg(cfg, tmp_path)
    monkeypatch.delenv("CLOUDFLARE_ACCOUNT_ID", raising=False)
    monkeypatch.delenv("CLOUDFLARE_API_TOKEN", raising=False)
    with pytest.raises(StageResult, match="credenciais Cloudflare ausentes"):
        media.make_images(_board(), tmp_path / "EP1", cfg, allow_paid=True)


def test_cloudflare_selection_generates_only_requested_scenes(cfg, tmp_path, monkeypatch):
    _cfg(cfg, tmp_path, calls=3, day=3)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "token")
    jpeg = base64.b64decode(
        "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////"
        "wAALCAABAAEBAREA/8QAFQABAQAAAAAAAAAAAAAAAAAAAAb/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIQAxAAAAF//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABBQJ//8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAgBAwEBPwF//8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAgBAgEBPwF//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQAGPwJ//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPyF//9k="
    )
    calls = []
    monkeypatch.setattr(media, "_cloudflare_generate",
                        lambda *args, **kwargs: calls.append(args) or jpeg)
    episode = tmp_path / "EP1"
    result = media.make_images(_board(10), episode, cfg, allow_paid=True, scene_ids=[1, 8, 10])
    assert result["geradas"] == 3
    assert result["cenas_selecionadas"] == [1, 8, 10]
    assert len(calls) == 3
    folder = episode / "imagens"
    assert (folder / "cena_001.jpg").exists()
    assert (folder / "cena_008.jpg").exists()
    assert (folder / "cena_010.jpg").exists()
    assert not (folder / "cena_002.jpg").exists()


def test_cloudflare_selection_rejects_unknown_scene_before_api(cfg, tmp_path, monkeypatch):
    _cfg(cfg, tmp_path)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "token")
    monkeypatch.setattr(media, "_cloudflare_generate",
                        lambda *a, **k: pytest.fail("API não deveria ser chamada"))
    with pytest.raises(StageResult, match="cenas solicitadas inexistentes"):
        media.make_images(_board(3), tmp_path / "EP1", cfg, allow_paid=True, scene_ids=[1, 99])
    assert not media._cloudflare_usage_path(cfg).exists()


def test_cloudflare_invalid_dimensions_do_not_reserve_budget(cfg, tmp_path, monkeypatch):
    _cfg(cfg, tmp_path)
    cfg["imagens"]["cloudflare_width"] = 1001
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "token")
    monkeypatch.setattr(media, "_cloudflare_generate",
                        lambda *a, **k: pytest.fail("API não deveria ser chamada"))
    with pytest.raises(StageResult, match="dimensões Cloudflare"):
        media.make_images(_board(), tmp_path / "EP1", cfg, allow_paid=True)
    assert not media._cloudflare_usage_path(cfg).exists()
