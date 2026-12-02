from vbp.config import load_config
from vbp.script import target_words


def test_example_video_timing_settings_are_read_by_pipeline(tmp_path):
    cfg = load_config(path=tmp_path / "missing.toml")

    assert cfg.get_path("video.duracao_alvo_min") == 12
    assert cfg.get_path("video.palavras_por_minuto") == 140
    assert cfg.get_path("video.palavras_por_cena") == 55
    assert target_words(cfg) == 1680


def test_legacy_render_timing_settings_are_migrated(tmp_path):
    legacy = tmp_path / "legacy.toml"
    legacy.write_text(
        "[render]\n"
        "duracao_alvo_min = 12\n"
        "palavras_por_minuto = 150\n"
        "palavras_por_cena = 40\n",
        encoding="utf-8",
    )

    cfg = load_config(path=legacy)

    assert cfg.get_path("video.duracao_alvo_min") == 12
    assert cfg.get_path("video.palavras_por_minuto") == 150
    assert cfg.get_path("video.palavras_por_cena") == 40
    assert target_words(cfg) == 1800


def test_explicit_video_settings_override_legacy_render_values(tmp_path):
    config = tmp_path / "mixed.toml"
    config.write_text(
        "[video]\n"
        "duracao_alvo_min = 9\n"
        "[render]\n"
        "duracao_alvo_min = 12\n",
        encoding="utf-8",
    )

    cfg = load_config(path=config)

    assert cfg.get_path("video.duracao_alvo_min") == 9
    assert target_words(cfg) == 1260
