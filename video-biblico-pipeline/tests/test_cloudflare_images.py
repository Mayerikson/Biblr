"""Cloudflare image pipeline integration tests; all transports are fake/offline."""
import base64
from types import SimpleNamespace

import pytest

from vbp import media
from vbp.obs import StageResult


def _board(n=1):
    return {"cenas": [
        {"id": i, "texto": "Cena", "plano": "wide", "seed": 100 + i,
         "prompt_imagem": f"documentary scene {i}", "referencias": []}
        for i in range(1, n + 1)
    ]}


def _cfg(cfg, tmp_path):
    cfg["imagens"].update({
        "provedor": "cloudflare",
        "cloudflare_width": 1024,
        "cloudflare_height": 576,
        "cloudflare_model": "flux-test",
    })
    cfg["geral"]["workspace"] = str(tmp_path / "workspace")
    return cfg


JPEG = base64.b64decode(
        "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////"
        "wAALCAABAAEBAREA/8QAFQABAQAAAAAAAAAAAAAAAAAAAAb/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIQAxAAAAF//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABBQJ//8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAgBAwEBPwF//8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAgBAgEBPwF//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQAGPwJ//8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPyF//9k="
)


class FakeGovernedImageAdapter:
    def __init__(self, *, fail_at=None, image=JPEG):
        self.requests = []
        self.fail_at = fail_at
        self.image = image

    def generate(self, request):
        self.requests.append(request)
        if self.fail_at == len(self.requests):
            raise TimeoutError("simulated transport timeout")
        return SimpleNamespace(
            value=self.image,
            reservation_id=f"reservation-{len(self.requests)}",
            reservation_status="SETTLED_ESTIMATED",
        )


def test_cloudflare_dry_run_blocks_before_adapter(cfg, tmp_path):
    _cfg(cfg, tmp_path)
    adapter = FakeGovernedImageAdapter()
    with pytest.raises(StageResult, match="--images-live"):
        media.make_images(_board(), tmp_path / "EP1", cfg, governed_image_adapter=adapter)
    assert adapter.requests == []


def test_cloudflare_live_flag_without_governed_adapter_fails_closed(cfg, tmp_path, monkeypatch):
    _cfg(cfg, tmp_path)
    monkeypatch.setattr(media, "_cloudflare_generate",
                        lambda *a, **k: pytest.fail("legacy direct transport must never run"))
    with pytest.raises(StageResult, match="adaptador multimodal governado"):
        media.make_images(_board(), tmp_path / "EP1", cfg, allow_paid=True)
    assert not media._cloudflare_usage_path(cfg).exists()


def test_governed_adapter_generates_and_cache_reuses_image(cfg, tmp_path):
    _cfg(cfg, tmp_path)
    adapter = FakeGovernedImageAdapter()
    episode = tmp_path / "EP1"
    result = media.make_images(
        _board(), episode, cfg, allow_paid=True,
        governed_image_adapter=adapter, editorial_profile_id="biblr-biblical",
    )
    assert result["geradas"] == 1
    assert len(adapter.requests) == 1
    request = adapter.requests[0]
    assert request.task_id == "EP1:cena_001"
    assert request.editorial_profile_id == "biblr-biblical"
    assert request.width == 1024 and request.height == 576
    target = episode / "imagens" / "cena_001.jpg"
    assert target.is_file()
    assert (episode / "imagens" / "cena_001.jpg.json").is_file()

    cached = media.make_images(
        _board(), episode, cfg, allow_paid=True,
        governed_image_adapter=adapter, editorial_profile_id="biblr-biblical",
    )
    assert cached["geradas"] == 0 and cached["reaproveitadas"] == 1
    assert len(adapter.requests) == 1


def test_governed_adapter_processes_only_selected_scenes(cfg, tmp_path):
    _cfg(cfg, tmp_path)
    adapter = FakeGovernedImageAdapter()
    result = media.make_images(
        _board(4), tmp_path / "EP2", cfg, allow_paid=True, scene_ids=[2, 4],
        governed_image_adapter=adapter,
    )
    assert result["cenas_selecionadas"] == [2, 4]
    assert [r.operation_id for r in adapter.requests] == ["generate", "generate"]
    folder = tmp_path / "EP2" / "imagens"
    assert (folder / "cena_002.jpg").is_file()
    assert (folder / "cena_004.jpg").is_file()
    assert not (folder / "cena_001.jpg").exists()


def test_governed_adapter_timeout_is_not_retried_by_pipeline(cfg, tmp_path):
    _cfg(cfg, tmp_path)
    adapter = FakeGovernedImageAdapter(fail_at=1)
    with pytest.raises(StageResult, match="Verifique a reserva no ledger"):
        media.make_images(
            _board(), tmp_path / "EP3", cfg, allow_paid=True,
            governed_image_adapter=adapter,
        )
    assert len(adapter.requests) == 1
    assert not (tmp_path / "EP3" / "imagens" / "cena_001.jpg").exists()


def test_governed_adapter_requires_editorial_profile(cfg, tmp_path):
    _cfg(cfg, tmp_path)
    adapter = FakeGovernedImageAdapter()
    with pytest.raises(StageResult, match="perfil editorial ausente"):
        media.make_images(
            _board(), tmp_path / "EP4", cfg, allow_paid=True,
            governed_image_adapter=adapter, editorial_profile_id="",
        )
    assert adapter.requests == []



def test_cloudflare_cache_invalidates_when_visual_style_changes(cfg, tmp_path):
    _cfg(cfg, tmp_path)
    adapter = FakeGovernedImageAdapter()
    episode = tmp_path / "EP5"
    media.make_images(
        _board(), episode, cfg, allow_paid=True,
        governed_image_adapter=adapter,
    )
    cfg["imagens"]["estilo"] = "new visual identity"
    refreshed = media.make_images(
        _board(), episode, cfg, allow_paid=True,
        governed_image_adapter=adapter,
    )
    assert refreshed["geradas"] == 1
    assert len(adapter.requests) == 2
    assert adapter.requests[0].prompt != adapter.requests[1].prompt



def test_governed_adapter_preserves_png_extension_and_sidecar(cfg, tmp_path):
    from io import BytesIO
    from PIL import Image

    _cfg(cfg, tmp_path)
    buffer = BytesIO()
    Image.new("RGB", (1024, 576), (20, 40, 60)).save(buffer, format="PNG")
    adapter = FakeGovernedImageAdapter(image=buffer.getvalue())
    episode = tmp_path / "EP6"

    result = media.make_images(
        _board(), episode, cfg, allow_paid=True,
        governed_image_adapter=adapter, editorial_profile_id="biblr-biblical",
    )

    folder = episode / "imagens"
    assert result["geradas"] == 1
    assert (folder / "cena_001.png").is_file()
    assert (folder / "cena_001.png.json").is_file()
    assert not (folder / "cena_001.jpg").exists()
    assert not (folder / "cena_001.jpg.json").exists()



def test_cloudflare_format_change_replaces_stale_cached_extension(cfg, tmp_path):
    from io import BytesIO
    from PIL import Image

    _cfg(cfg, tmp_path)
    episode = tmp_path / "EP7"
    adapter = FakeGovernedImageAdapter()
    media.make_images(
        _board(), episode, cfg, allow_paid=True,
        governed_image_adapter=adapter, editorial_profile_id="biblr-biblical",
    )
    assert (episode / "imagens" / "cena_001.jpg").is_file()

    buffer = BytesIO()
    Image.new("RGB", (1024, 576), (70, 40, 20)).save(buffer, format="PNG")
    adapter.image = buffer.getvalue()
    changed_board = _board()
    changed_board["cenas"][0]["prompt_imagem"] = "changed documentary scene"
    result = media.make_images(
        changed_board, episode, cfg, allow_paid=True,
        governed_image_adapter=adapter, editorial_profile_id="biblr-biblical",
    )

    folder = episode / "imagens"
    assert result["geradas"] == 1
    assert (folder / "cena_001.png").is_file()
    assert (folder / "cena_001.png.json").is_file()
    assert not (folder / "cena_001.jpg").exists()
    assert not (folder / "cena_001.jpg.json").exists()
