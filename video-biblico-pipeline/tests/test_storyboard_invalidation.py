from vbp.pipeline import STORYBOARD_RULES_VERSION
from vbp.state import sha256_text


def test_storyboard_rules_version_invalidates_previously_cached_artifacts():
    previous_hash = sha256_text("same roteiro", "2", "same config", "same prompt")
    current_hash = sha256_text(
        "same roteiro",
        STORYBOARD_RULES_VERSION,
        "same config",
        "same prompt",
    )

    assert STORYBOARD_RULES_VERSION == "8"
    assert current_hash != previous_hash


def test_storyboard_uses_context_in_hash_and_keeps_raw_llm_response_out_of_cache(make_pipeline, episode, cfg):
    import json

    from conftest import SpyProvider

    marker = "marcador-sintetico"
    provider = SpyProvider(lambda _: json.dumps({"cenas": [
        {"id": 1, "descricao": f"Manuscrito antigo sobre mesa neutra. Bearer {marker}"},
    ]}))
    p = make_pipeline(providers=[provider])
    p.state.add_episode(*episode)
    d = p.ep_dir("EP001")
    d.mkdir(parents=True)
    (d / "roteiro.json").write_text(
        json.dumps({"gancho": "Um mapa mostra a posição das cavernas."}), encoding="utf-8",
    )
    result = p.run("EP001", rebuild_storyboard=True)
    assert result["status"] == "PASS"
    original = p.state.artifact("EP001", "STORYBOARD")["input_hash"]
    cache_key = sha256_text(provider.name, provider.model, "0.30", provider.prompts[0])
    assert p.state.cache_get(cache_key) is None
    assert marker not in (d / "storyboard.json").read_text()
    assert marker not in (d / "storyboard.json.explain.json").read_text()
    assert marker not in p.obs.events_path.read_text()

    cfg["roteiro"]["tipo_conteudo"] = "documental"
    p = make_pipeline(providers=[provider])
    p.stage_storyboard(p.state.episode("EP001"), {})
    assert p.state.artifact("EP001", "STORYBOARD")["input_hash"] != original
    assert json.loads((d / "storyboard.json").read_text())["cenas"][0]["tipo_visual"] == "visualizacao_geografica"
