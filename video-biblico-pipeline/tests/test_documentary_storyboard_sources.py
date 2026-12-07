from vbp.storyboard import split_scenes


def test_documentary_storyboard_carries_section_sources_to_each_scene():
    script = {
        "gancho": "Uma descoberta mudou a pesquisa histórica.",
        "secoes": [
            {
                "texto": "A primeira seção apresenta o contexto arqueológico. O local preservou documentos antigos.",
                "referencias": ["Manuscritos do Mar Morto"],
            },
            {
                "texto": "A segunda seção examina um manuscrito específico. Sua escrita revela variantes textuais.",
                "referencias": ["Grande Rolo de Isaías (1QIsaᵃ)", "Manuscritos da Caverna 4"],
            },
        ],
        "conclusao": "Os documentos continuam relevantes para a pesquisa.",
    }

    scenes = split_scenes(script, words_per_scene=8)

    section_one = [scene for scene in scenes if scene["origem"] == "secao_1"]
    section_two = [scene for scene in scenes if scene["origem"] == "secao_2"]

    assert section_one
    assert section_two
    assert all(scene["referencias"] == ["Manuscritos do Mar Morto"] for scene in section_one)
    assert all(
        scene["referencias"] == ["Grande Rolo de Isaías (1QIsaᵃ)", "Manuscritos da Caverna 4"]
        for scene in section_two
    )


def test_storyboard_does_not_invent_sources_for_hook_or_conclusion():
    script = {
        "gancho": "Uma descoberta mudou a pesquisa histórica.",
        "secoes": [
            {"texto": "O estudo revelou documentos antigos.", "referencias": ["Fonte autorizada"]},
        ],
        "conclusao": "A pesquisa continua.",
    }

    scenes = split_scenes(script, words_per_scene=100)

    hook = next(scene for scene in scenes if scene["origem"] == "gancho")
    conclusion = next(scene for scene in scenes if scene["origem"] == "conclusao")

    assert hook["referencias"] == []
    assert conclusion["referencias"] == []
