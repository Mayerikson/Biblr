import json

from vbp.config import load_config
from vbp.script import validate_script, failed


def test_segmented_generation_uses_small_independent_calls(make_pipeline, episode):
    provider = None
    pipeline = make_pipeline()
    pipeline.state.add_episode(*episode)

    summary = pipeline.run("EP001", until="ROTEIRO")
    assert summary["stages"][0]["status"] == "PASS"

    directory = pipeline.ep_dir("EP001")
    script = json.loads((directory / "roteiro.json").read_text(encoding="utf-8"))
    explain = json.loads((directory / "roteiro.json.explain.json").read_text(encoding="utf-8"))

    assert 6 <= len(script["secoes"]) <= 8
    assert explain["modo_geracao"] == "segmentado"
    assert len(explain["tentativas"][0]["secoes"]) == len(script["secoes"])
    assert not (directory / "roteiro.progresso.json").exists()


def test_documentary_mode_accepts_only_episode_declared_sources(tmp_path):
    cfg = load_config(
        path=tmp_path / "missing.toml",
        overrides={
            "video": {"duracao_alvo_min": 1, "palavras_por_minuto": 140},
            "roteiro": {"tipo_conteudo": "documental", "secoes_min": 6, "secoes_max": 6,
                        "tolerancia_palavras": 0.35},
        },
    )
    allowed = ["Grande Rolo de Isaías (1QIsaᵃ)", "Manuscritos da Caverna 4"]
    section_text = (
        "Os fragmentos preservados permitem estudar a transmissão textual e seu contexto histórico. "
        "A análise exige cautela e comparação entre testemunhos documentais."
    )
    pov = section_text.split(".")[0]
    cta = "Se esta pesquisa foi útil, compartilhe com alguém."
    data = {
        "titulo": "Os Manuscritos do Mar Morto",
        "texto_thumbnail": "TEXTOS ANTIGOS",
        "gancho": "Uma descoberta arqueológica abriu novas perguntas sobre a história.",
        "momento_pov": pov,
        "cta_compartilhamento": cta,
        "secoes": [
            {"titulo": f"Seção {i}", "texto": section_text, "referencias": [allowed[i % 2]]}
            for i in range(6)
        ],
        "conclusao": "A pesquisa histórica depende de fontes e método. " + cta,
        "descricao_youtube": "Documentário sobre os manuscritos e sua preservação.",
    }

    assert failed(validate_script(data, cfg, allowed_references=allowed)) == []

    data["secoes"][2]["referencias"] = ["Fonte não declarada"]
    checks = validate_script(data, cfg, allowed_references=allowed)
    assert any(item["check"] == "referencias_validas" and item["status"] == "FAIL" for item in checks)


def test_segmented_generation_resumes_completed_sections(tmp_path, cfg, episode):
    from vbp.config import load_config
    from conftest import SpyProvider
    from vbp.pipeline import Pipeline
    from vbp import demo

    limited = load_config(
        path=tmp_path / "missing.toml",
        overrides={
            "geral": {"workspace": str(tmp_path / "resume-ws")},
            "video": {"largura": 320, "altura": 180, "fps": 10, "duracao_alvo_min": 1,
                      "palavras_por_minuto": 140, "palavras_por_cena": 30},
            "imagens": {"provedor": "placeholder"},
            "narracao": {"provedor": "silencio"},
            "orcamento": {"max_chamadas_llm": 2},
        },
    )
    first_provider = SpyProvider(demo.responder)
    first = Pipeline(limited, providers=[first_provider], echo=False)
    first.state.add_episode(*episode)
    blocked = first.run("EP001", until="ROTEIRO")
    assert blocked["stages"][0]["status"] == "BLOCKED"

    progress_file = first.ep_dir("EP001") / "roteiro.progresso.json"
    progress = json.loads(progress_file.read_text(encoding="utf-8"))
    assert "0" in progress["sections"]
    assert "1" not in progress["sections"]

    resumed_cfg = load_config(
        path=tmp_path / "missing.toml",
        overrides={
            "geral": {"workspace": str(tmp_path / "resume-ws")},
            "video": {"largura": 320, "altura": 180, "fps": 10, "duracao_alvo_min": 1,
                      "palavras_por_minuto": 140, "palavras_por_cena": 30},
            "imagens": {"provedor": "placeholder"},
            "narracao": {"provedor": "silencio"},
            "orcamento": {"max_chamadas_llm": 30},
        },
    )
    second_provider = SpyProvider(demo.responder)
    second = Pipeline(resumed_cfg, providers=[second_provider], echo=False)
    resumed = second.run("EP001", until="ROTEIRO")

    assert resumed["stages"][0]["status"] == "PASS"
    assert not progress_file.exists()
    assert not any(prompt.startswith("ETAPA: roteiro_plano") for prompt in second_provider.prompts)
    assert not any("Seção 1 de" in prompt for prompt in second_provider.prompts)


def test_research_grounded_mode_blocks_when_corpus_has_no_direct_claims(tmp_path, episode):
    from conftest import SpyProvider
    from vbp.pipeline import Pipeline

    cfg = load_config(
        path=tmp_path / "research-required.toml",
        overrides={
            "geral": {"workspace": str(tmp_path / "research-required-workspace")},
            "roteiro": {
                "tipo_conteudo": "documental",
                "geracao_segmentada": True,
                "secoes_min": 6,
                "secoes_max": 6,
            },
            "research": {
                "require_evidence": True,
                "editorial_profile_id": "biblr-biblical",
                "min_direct_claims": 6,
            },
        },
    )
    provider = SpyProvider()
    pipeline = Pipeline(cfg, providers=[provider], echo=False)
    pipeline.state.add_episode(*episode)

    summary = pipeline.run("EP001", until="ROTEIRO")
    assert summary["stages"][0]["status"] == "BLOCKED"
    assert "nenhuma evidência indexada" in summary["stages"][0]["reason"]
    assert provider.prompts == []
    assert not (pipeline.ep_dir("EP001") / "roteiro.json").exists()


def test_pipeline_autonomous_research_requires_explicit_network_and_llm_flags(tmp_path, episode):
    from conftest import SpyProvider
    from vbp.pipeline import Pipeline

    cfg = load_config(
        path=tmp_path / "research-auto-denied.toml",
        overrides={
            "geral": {"workspace": str(tmp_path / "research-auto-denied-workspace")},
            "roteiro": {"tipo_conteudo": "documental", "geracao_segmentada": True},
            "research": {
                "require_evidence": True,
                "auto_run": True,
                "allow_network": False,
                "allow_llm": True,
                "editorial_profile_id": "biblr-biblical",
            },
        },
    )
    provider = SpyProvider()
    pipeline = Pipeline(cfg, providers=[provider], echo=False)
    pipeline.state.add_episode(*episode)

    summary = pipeline.run("EP001", until="ROTEIRO")
    assert summary["stages"][0]["status"] == "BLOCKED"
    assert "allow_network=true" in summary["stages"][0]["reason"]
    assert provider.prompts == []


def test_pipeline_persists_one_opt_in_research_attempt_before_script_gate(tmp_path, episode, monkeypatch):
    from conftest import SpyProvider
    from vbp.pipeline import Pipeline
    from vbp import research_cli

    calls = []

    def fake_run_research(store, llm, topic, **kwargs):
        calls.append({"topic": topic, **kwargs})
        return {"status": "PARTIAL", "reason": "simulated insufficient corpus"}

    monkeypatch.setattr(research_cli, "run_research", fake_run_research)
    cfg = load_config(
        path=tmp_path / "research-auto-enabled.toml",
        overrides={
            "geral": {"workspace": str(tmp_path / "research-auto-enabled-workspace")},
            "roteiro": {"tipo_conteudo": "documental", "geracao_segmentada": True},
            "research": {
                "require_evidence": True,
                "auto_run": True,
                "allow_network": True,
                "allow_llm": True,
                "editorial_profile_id": "biblr-biblical",
                "min_direct_claims": 6,
            },
        },
    )
    provider = SpyProvider()
    pipeline = Pipeline(cfg, providers=[provider], echo=False)
    pipeline.state.add_episode(*episode)

    summary = pipeline.run("EP001", until="ROTEIRO")
    report_path = pipeline.ep_dir("EP001") / "pesquisa.json"
    assert summary["stages"][0]["status"] == "BLOCKED"
    assert len(calls) == 1
    assert report_path.is_file()
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["result"]["status"] == "PARTIAL"
    assert provider.prompts == []
