from vbp.config import load_config
from vbp.script import failed, validate_script


def _documentary_cfg(tmp_path):
    return load_config(
        path=tmp_path / "missing.toml",
        overrides={
            "video": {"duracao_alvo_min": 1, "palavras_por_minuto": 10},
            "roteiro": {
                "tipo_conteudo": "documental",
                "secoes_min": 6,
                "secoes_max": 6,
                "tolerancia_palavras": 2.0,
            },
        },
    )


def _script(hook, cta):
    section_text = (
        "Os manuscritos preservam testemunhos antigos e permitem comparar "
        "tradições textuais em seu contexto histórico."
    )
    return {
        "titulo": "Os Manuscritos do Mar Morto",
        "texto_thumbnail": "TEXTOS ANTIGOS",
        "gancho": hook,
        "momento_pov": "A pesquisa histórica exige cuidado com as evidências.",
        "cta_compartilhamento": cta,
        "secoes": [
            {
                "titulo": f"Seção {index}",
                "texto": section_text,
                "referencias": ["Grande Rolo de Isaías"],
            }
            for index in range(1, 7)
        ],
        "conclusao": "A história continua aberta à investigação. " + cta,
        "descricao_youtube": "Documentário sobre os Manuscritos do Mar Morto.",
    }


def test_documentary_hook_must_be_complete(tmp_path):
    cfg = _documentary_cfg(tmp_path)
    allowed = ["Grande Rolo de Isaías"]
    script = _script(
        "Entre 1947 e 1956, a região desértica de Qumran",
        "Se esta pesquisa foi útil, compartilhe com alguém.",
    )

    checks = validate_script(script, cfg, allowed_references=allowed)

    assert any(
        item["check"] == "gancho_documental_completo" and item["status"] == "FAIL"
        for item in checks
    )


def test_documentary_cta_must_contain_an_explicit_invitation(tmp_path):
    cfg = _documentary_cfg(tmp_path)
    allowed = ["Grande Rolo de Isaías"]
    script = _script(
        "Uma descoberta arqueológica abriu novas perguntas sobre a história.",
        "Garantindo sua relevância duradoura.",
    )

    checks = validate_script(script, cfg, allowed_references=allowed)

    assert any(
        item["check"] == "cta_documental_com_convite" and item["status"] == "FAIL"
        for item in checks
    )


def test_documentary_hook_and_cta_pass_when_complete(tmp_path):
    cfg = _documentary_cfg(tmp_path)
    allowed = ["Grande Rolo de Isaías"]
    script = _script(
        "Uma descoberta no deserto revelou documentos que mudariam nossa compreensão da história.",
        "Se este conteúdo ampliou sua compreensão, compartilhe com alguém interessado no tema.",
    )

    checks = validate_script(script, cfg, allowed_references=allowed)

    assert not failed(checks)
