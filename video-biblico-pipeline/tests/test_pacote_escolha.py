"""MVP12, tarefa 4: o pacote guarda só o que o Founder escolheu, e a aprovação vale só para o que ele viu."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import pacote as cli  # noqa: E402
from vbp import ficha, pacote, publish  # noqa: E402
from vbp.state import sha256_file  # noqa: E402

GERADA = {"origem": "gerada", "licenca": "Apache-2.0", "situacao": "GENERATED"}
REAL = {"origem": "acervo", "licenca": "CC BY 4.0", "situacao": "CC_BY", "autor": "Ana", "pagina": "https://exemplo.org/1", "titulo": "Polvo"}
TUDO = {"titulo": 1, "capa": 3, "infantil": True, "aviso_ia": True, "horario": "aceito", "capa_conferida": True}


def ler(folder, name="pacote.json"):
    return json.loads((folder / name).read_text(encoding="utf-8"))


def mudar(folder, name, **values):
    (folder / name).write_text(json.dumps((ler(folder, name) if (folder / name).exists() else {}) | values), encoding="utf-8")


def linhas(*vetadas):
    return [{"capa": n, "vetada": n in vetadas, "horizontal": {"arquivo": f"capa-{n}.jpg"}, "pontos": {"total": None}} for n in (1, 2, 3)]


def textos(sha):
    return {"video_sha256": sha, "titulos": [{"titulo": "Por que o polvo tem três corações?"}, {"titulo": "O sangue azul"}], "descricao": "O polvo.",
            "fontes": [], "hashtags": ["#polvo"], "palavras_chave": ["polvo"], "creditos": [], "imagem_gerada": True, "pendencias": []}


@pytest.fixture
def pasta(tmp_path):
    """Como sai do montar: capa 2 barrada, nada escolhido. A ficha ainda sem canal e sem nota."""
    (tmp_path / "video.mp4").write_bytes(b"video")
    (tmp_path / "legendas.srt").write_text("1\n", encoding="utf-8")
    for n in (1, 2, 3):
        (tmp_path / f"capa-{n}.jpg").write_bytes(b"capa %d" % n)
    sha = sha256_file(tmp_path / "video.mp4")
    mudar(tmp_path, "dossie.json", video_sha256=sha, cenas=[GERADA, REAL])
    mudar(tmp_path, "ficha.json", **dict.fromkeys(ficha.ENTREGA, "x") | {"schema": ficha.SCHEMA, "idioma": "pt-BR", "video_sha256": sha},
          resultados=dict.fromkeys(ficha.LEITURAS))
    (tmp_path / "capas.json").write_text(json.dumps({"capas": linhas(2)}), encoding="utf-8")
    pacote.montar(tmp_path, tmp_path, textos(sha), {"capas": linhas(2)}, None, {"opcoes": ["2099-01-06T15:00:00-03:00"]})
    return tmp_path


@pytest.fixture
def aprovada(pasta):
    pacote.escolher(pasta, **TUDO)
    assert pacote.aprovar(pasta, pacote.conferir(pasta)["codigo"])["aprovado"]
    return pasta


def caiu(folder):
    assert ler(folder)["aprovado_em"] is None and not (folder / pacote.APROVACAO).exists()
    assert pacote.SEM_APROVACAO in publish.ensaiar(folder)["faltas"]      # o MVP13 também vê


def test_only_the_title_comes_chosen_when_no_cover_has_points(pasta):
    pack = ler(pasta)
    assert pack["titulo_escolhido"] == pack["titulos"][0]
    assert [pack[k] for k in ("capa_escolhida", "infantil", "aprovado_em")] == [None] * 3
    assert {pacote.CONFERIR_CAPA, pacote.ACEITAR_HORARIO, pacote.CONFIRMAR_AVISO} == set(pack["pendencias"])      # sugestão não vale como resposta
    pacote.escolher(pasta, infantil=True)
    assert ler(pasta) == pack | {"infantil": True}


def test_choices_then_approval_without_new_fields(pasta):
    before = set(ler(pasta))
    pacote.escolher(pasta, **TUDO)
    pack = ler(pasta)
    assert pack["capa_escolhida"] == "capa-3.jpg" and pack["pendencias"] == [] and pack["aprovado_em"] is None      # capa 3 da página, 2ª da lista
    now = pacote.aprovar(pasta, pacote.conferir(pasta)["codigo"])
    assert now["aprovado"] and set(ler(pasta)) == before == set(ler(ROOT / "tests/fixtures/publicar"))
    # canal, nota e gancho não impedem o pacote, mas o MVP13 continua barrando o envio
    assert set(now["da_ficha"]) == set(publish.NA_FICHA.values()) and now["plano"]["situacao"] == "FALTA"


@pytest.mark.parametrize("choice, reason", [
    ({}, "pelo menos uma"), ({"titulo": 0}, "não existe título"), ({"titulo": 3}, "não existe título"), ({"capa": 2}, "não está no pacote"),
    ({"capa_conferida": True}, "escolha a capa antes"), ({"horario": "2020-01-01T10:00:00-03:00"}, "passado"), ({"horario": "2099-01-01T10:00"}, "fuso"),
    ({"titulo": 1, "capa": 9}, "não está no pacote"),
])
def test_invalid_choice_changes_nothing(pasta, choice, reason):
    before = ler(pasta)
    with pytest.raises(ValueError, match=reason):
        pacote.escolher(pasta, **choice)
    assert ler(pasta) == before


@pytest.mark.parametrize("scene, reason", [
    (REAL | {"licenca": ""}, "sem licença confirmada"), (REAL | {"autor": ""}, "falta autor ou endereço"), (REAL | {"licenca": "CC BY-NC 4.0"}, "proíbe")])
def test_missing_licence_or_credit_blocks_with_the_reason(pasta, scene, reason):
    pacote.escolher(pasta, **TUDO)
    mudar(pasta, "dossie.json", cenas=[GERADA, scene])
    with pytest.raises(ValueError, match=reason):
        pacote.aprovar(pasta, pacote.conferir(pasta)["codigo"])
    caiu(pasta)


def test_generated_image_without_ai_notice_cannot_be_approved(pasta):
    pacote.escolher(pasta, **TUDO | {"aviso_ia": False})
    with pytest.raises(ValueError, match="gerada por IA"):
        pacote.aprovar(pasta, pacote.conferir(pasta)["codigo"])


def test_approval_needs_the_page_the_founder_saw(pasta):
    pacote.escolher(pasta, **TUDO)
    seen = pacote.conferir(pasta)["codigo"]
    pacote.escolher(pasta, titulo=2)
    with pytest.raises(ValueError, match="mudou depois da página"):
        pacote.aprovar(pasta, seen)
    caiu(pasta)


def test_cover_image_changed_after_approval_drops_it(aprovada):
    (aprovada / "capa-3.jpg").write_bytes(b"outra imagem, mesmo nome")
    now = pacote.conferir(aprovada)
    assert "caiu" in now["caiu"] and not now["aprovado"] and pacote.CONFERIR_CAPA in ler(aprovada)["pendencias"]
    caiu(aprovada)
    assert now["codigo"] == pacote.conferir(aprovada)["codigo"]      # o código da página é o do pacote já corrigido


@pytest.mark.parametrize("name", ["video.mp4", "legendas.srt", "dossie.json", "pacote.json"])
def test_any_other_seen_file_changed_drops_it(aprovada, name):
    if name.endswith("json"):
        mudar(aprovada, name, descricao="outro texto")
    else:
        (aprovada / name).write_bytes(b"outro")
    assert pacote.conferir(aprovada)["caiu"]
    caiu(aprovada)


def test_changing_a_choice_drops_it_and_the_same_choice_does_not(aprovada):
    assert pacote.escolher(aprovada, **TUDO) == [] and pacote.conferir(aprovada)["aprovado"]
    assert "caiu" in pacote.escolher(aprovada, capa=1)[0]
    assert pacote.CONFERIR_CAPA in ler(aprovada)["pendencias"]      # capa nova, conferência nova
    caiu(aprovada)


@pytest.mark.parametrize("veto, kept", [(3, None), (1, "capa-3.jpg")])
def test_veto_drops_it(aprovada, veto, kept):
    pacote.vetar(aprovada, veto)
    assert ler(aprovada)["capa_escolhida"] == kept and f"capa-{veto}.jpg" not in ler(aprovada)["capas"]
    caiu(aprovada)


def test_remaking_the_covers_drops_it_even_if_it_stops_halfway(aprovada):
    pacote.trocar_capas(aprovada, None)      # o que capas() faz antes de gravar a primeira imagem
    assert ler(aprovada)["capas"] == [] and ler(aprovada)["capa_escolhida"] is None
    caiu(aprovada)
    pacote.trocar_capas(aprovada, linhas())
    assert len(ler(aprovada)["capas"]) == 3 and ler(aprovada)["pendencias"] == [pacote.CONFERIR_CAPA]


def test_building_again_stops_and_only_starts_over_when_asked(aprovada):
    before, args = ler(aprovada), (aprovada, aprovada, textos(ler(aprovada)["video_sha256"]), {"capas": linhas(2)})
    with pytest.raises(ValueError, match="--refazer"):
        pacote.montar(*args)
    assert ler(aprovada) == before
    pacote.montar(*args, refazer=True)
    assert ler(aprovada)["capa_escolhida"] is None and ler(aprovada)["infantil"] is None
    caiu(aprovada)


def test_approval_written_by_hand_is_not_accepted(pasta):
    pacote.escolher(pasta, **TUDO)
    mudar(pasta, "pacote.json", aprovado_em="2098-12-31T12:00:00-03:00")
    assert pacote.conferir(pasta)["caiu"]
    caiu(pasta)


def test_pages_warn_about_audio_and_about_the_ai_voice_only_when_empty(pasta):
    page = cli.conferencia(pacote.conferir(pasta), pasta)
    assert cli.SEM_AUDIO in page and cli.VOZ_IA not in page and "Ainda não dá para aprovar" in page
    mudar(pasta, "pacote.json", aviso_ia=None)
    assert cli.VOZ_IA in cli.conferencia(pacote.conferir(pasta), pasta)
    texts = textos("x") | {"titulos": [{"titulo": "T", "prova": "P"}], "motivo_do_primeiro": "m"}
    for ai in (None, True):
        page = cli.pagina(pasta, ler(pasta) | {"aviso_ia": ai, "pendencias": [pacote.SEM_CAPA]}, texts, None)
        assert (cli.VOZ_IA in page) == (ai is None) and cli.SEM_AUDIO in page and "infantil sim" in page


def test_command_line_from_choice_to_approval(pasta, monkeypatch, capsys):
    def run(*args):
        monkeypatch.setattr(sys, "argv", ["pacote.py", *args])
        return cli.main()
    folder = str(pasta)
    assert run("conferir", folder) == 1 and "FALTA" in capsys.readouterr().out
    assert run("escolher", folder, "--titulo", "1", "--capa", "3", "--infantil", "sim", "--aviso-ia", "sim", "--horario", "aceito", "--capa-conferida") == 0
    out = capsys.readouterr().out
    assert "PRONTO PARA O SEU APROVO" in out and cli.SEM_AUDIO in out and ler(pasta)["infantil"] is True
    assert run("aprovar", folder, "--codigo", "errado") == 1 and ler(pasta)["aprovado_em"] is None
    capsys.readouterr()
    assert run("aprovar", folder, "--codigo", pacote.conferir(pasta)["codigo"]) == 0 and "APROVADO. Nada foi enviado." in capsys.readouterr().out
    assert "Pacote aprovado por você" in (pasta / "conferencia.html").read_text(encoding="utf-8")
