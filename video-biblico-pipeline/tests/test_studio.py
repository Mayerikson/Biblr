"""Images drawn on several machines come back only if they match the storyboard."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import studio  # noqa: E402
from vbp.assets import Manifest  # noqa: E402
from vbp.state import sha256_text  # noqa: E402


@pytest.fixture
def world(tmp_path):
    ep = tmp_path / "EP001"
    ep.mkdir()
    scenes = [{"id": i, "prompt_imagem": f"frame {i}"} for i in range(1, 6)]
    (ep / "storyboard.json").write_text(json.dumps({"cenas": scenes}), encoding="utf-8")
    folders = []
    for group in studio.plan(ep, 2):
        folder = tmp_path / f"m{len(folders)}"
        folder.mkdir()
        manifest = Manifest(folder)
        for i in map(int, group.split(",")):
            image = folder / f"cena_{i:03d}.png"
            image.write_bytes(b"picture %d" % i)
            Path(f"{image}.json").write_text(json.dumps({"prompt_sha256": sha256_text(f"frame {i}")}), encoding="utf-8")
            manifest.record(image.stem, image, f"key{i}", generated=True)
        folders.append(folder)
    return ep, folders


def test_every_scene_is_planned_once_and_joined(world):
    ep, folders = world
    assert studio.plan(ep, 2) == ["1,3,5", "2,4"] and len(studio.plan(ep, 99)) == 5
    assert studio.join(ep, folders) == 5
    joined = Manifest(ep / "imagens").data
    assert len(joined) == 5 and joined["cena_003"]["entrada"] == "key3" and joined["cena_003"]["gerado"] is True


def test_captions_never_leave_a_word_alone():
    from vbp.media import build_srt, caption_chunks
    text = ("Uma tempestade de areia surge, cegando o horizonte e chicoteando sua pele curtida. "
            "Ele vira o recipiente e molha apenas a argila do jarro, evitando que o calor a rache. Ele para.")
    chunks = caption_chunks(text.split(), 12)
    assert [w for c in chunks for w in c] == text.split()
    assert all(3 <= len(c) <= 12 for c in chunks[:-1]) and chunks[0][-1] == "surge,"
    long = ["palavra"] * 49
    assert all(9 <= len(c) <= 12 for c in caption_chunks(long, 12))
    assert build_srt([(text, 9.0)]).count("-->") == len(chunks)


@pytest.mark.parametrize("damage", ["bytes", "prompt"])
def test_changed_images_are_refused(world, damage):
    ep, folders = world
    if damage == "bytes":
        (folders[0] / "cena_001.png").write_bytes(b"other")
    else:
        (folders[0] / "cena_001.png.json").write_text('{"prompt_sha256": "x"}', encoding="utf-8")
    with pytest.raises(ValueError, match="não confere"):
        studio.join(ep, folders)


def test_vertical_settings_keep_the_studio_and_stay_under_a_minute(tmp_path):
    import tomllib
    example = Path(__file__).resolve().parents[1] / "config" / "pipeline.studio.example.toml"
    before = tomllib.loads(example.read_text(encoding="utf-8"))
    text = studio.vertical(example.read_text(encoding="utf-8"))
    after = tomllib.loads(text)
    assert (after["video"]["largura"], after["video"]["altura"], after["video"]["legenda_gravada"]) == (1080, 1920, True)
    assert after["imagens"]["a1111_largura"] * 16 == after["imagens"]["a1111_altura"] * 9
    assert after["video"]["duracao_alvo_min"] * (1 + after["roteiro"]["tolerancia_palavras"]) * 60 <= 60
    assert after["imagens"]["estilo"].startswith(before["imagens"]["estilo"])
    assert {k: v for k, v in after.items() if k not in ("video", "imagens")} == {
        k: v for k, v in before.items() if k not in ("video", "imagens")}
    assert studio.vertical(text).count("largura = 1080") == 1
