"""MVP13, tarefa 1: ensaio da pasta do motor novo. Nenhum teste usa rede."""
import importlib.util
import json
import socket
from pathlib import Path

import pytest

from vbp import ficha, publish
from vbp.state import sha256_file

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("publicar", ROOT / "scripts/publicar.py")
publicar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publicar)

GERADA = {"origem": "gerada", "situacao": "GENERATED", "licenca": "imagem gerada; FLUX.2 klein 4B, Apache-2.0"}
REAL = {"origem": "acervo", "situacao": "CC_BY", "licenca": "CC BY 4.0", "titulo": "Gato", "autor": "Ana", "pagina": "https://exemplo.org/gato"}
CREDITO = "Gato — Ana — CC BY 4.0 — https://exemplo.org/gato"


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch):
    def block(*args, **kwargs):
        raise AssertionError("o ensaio tentou usar a rede")
    monkeypatch.setattr(socket.socket, "connect", block)


def mudar(folder, name, **values):
    path = folder / name
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    path.write_text(json.dumps(data | values, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def pasta(tmp_path):
    folder = tmp_path / "video"
    folder.mkdir()
    (folder / "video.mp4").write_bytes(b"video de teste")
    (folder / "legendas.srt").write_text("1\n", encoding="utf-8")
    (folder / "capa-1.jpg").write_bytes(b"capa")
    sha = sha256_file(folder / "video.mp4")
    (folder / "pacote.json").write_bytes((ROOT / "tests/fixtures/publicar/pacote.json").read_bytes())
    mudar(folder, "pacote.json", video_sha256=sha)
    mudar(folder, "dossie.json", video_sha256=sha, cenas=[GERADA, REAL, REAL])
    # como o motor entrega, mais o que o Founder anota; capa e horário vêm do pacote
    mudar(folder, "ficha.json", **{k: "x" for k in ficha.ENTREGA}, schema=ficha.SCHEMA)
    mudar(folder, "ficha.json", idioma="pt-BR", video_sha256=sha, canal="animais", tipo_de_gancho="misterio", nota_do_founder=4,
          capa=None, horario=None, resultados=dict.fromkeys(ficha.LEITURAS))
    return folder


def faltas(folder):
    plan = publish.ensaiar(folder)
    assert plan["enviado"] is False and plan["metadata"]["status"]["privacyStatus"] == "private"
    assert (plan["situacao"] == "PRONTO") == (not plan["faltas"])
    return "; ".join(plan["faltas"])


def test_pacote_completo_fica_pronto(pasta):
    plan = publish.ensaiar(pasta)
    assert plan["situacao"] == "PRONTO", plan["faltas"]
    assert plan["canal"] == "animais" and plan["capa"] == "capa-1.jpg"
    assert plan["horario"]["utc"] == "2099-01-07T00:00:00Z" and plan["horario"]["brasilia"] == "2099-01-06T21:00:00-03:00"
    assert plan["metadata"]["status"] == {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True,
                                          "publishAt": "2099-01-07T00:00:00Z"}
    description = plan["metadata"]["snippet"]["description"]
    assert description.count(CREDITO) == 1 and description.endswith("#gatos #curiosidades")


def test_credito_que_ja_esta_na_descricao_nao_repete(pasta):
    mudar(pasta, "pacote.json", descricao=f"Texto.\n{CREDITO}", creditos=[CREDITO])
    assert publish.ensaiar(pasta)["metadata"]["snippet"]["description"].count(CREDITO) == 1


def test_marcacoes_vem_do_pacote(pasta):
    mudar(pasta, "pacote.json", infantil=True, aviso_ia=False)
    mudar(pasta, "dossie.json", cenas=[REAL])
    status = publish.ensaiar(pasta)["metadata"]["status"]
    assert status["selfDeclaredMadeForKids"] is True and status["containsSyntheticMedia"] is False


def test_escolha_por_numero(pasta):
    mudar(pasta, "pacote.json", titulo_escolhido=2, capa_escolhida=1)
    plan = publish.ensaiar(pasta)
    assert plan["metadata"]["snippet"]["title"] == "O giro secreto do gato" and plan["capa"] == "capa-1.jpg"


@pytest.mark.parametrize("change, expected", [
    ({"titulo_escolhido": None}, "título não escolhido"),
    ({"titulo_escolhido": "Outro"}, "título não escolhido"),
    ({"titulo_escolhido": 0}, "título não escolhido"),
    ({"titulos": ["a" * 101], "titulo_escolhido": 1}, "não aceita este título"),
    ({"capa_escolhida": None}, "capa não escolhida"),
    ({"capa_escolhida": "capa-2.jpg"}, "não está na pasta"),
    ({"capas": ["../capa-1.jpg"], "capa_escolhida": 1}, "nome ou formato inválido"),
    ({"descricao": None}, "descrição vazia"),
    ({"descricao": "a" * 5000}, "o YouTube aceita 5000"),
    ({"descricao": "a < b"}, "tem < ou >"),
    ({"palavras_chave": ["a" * 99] * 6}, "palavras-chave passam"),
    ({"infantil": None}, "feito para crianças"),
    ({"aviso_ia": None}, "aviso de IA"),
    ({"aviso_ia": False}, "tem imagem gerada por IA"),
    ({"horario_sugerido": None}, "horário não definido"),
    ({"horario_sugerido": "2099-01-06T19:00:00"}, "sem fuso"),
    ({"horario_sugerido": "2020-01-06T19:00:00Z"}, "no passado"),
    ({"idioma": "en"}, "diferente do da ficha"),
    ({"idioma": None}, "idioma não informado"),
    ({"plataforma": "tiktok"}, "não é para o YouTube"),
    ({"pendencias": ["conferir a foto"]}, "conferir a foto"),
    ({"aprovado_em": None}, "não foi aprovado"),
    ({"video_sha256": "0"}, "pacote.json é de outro vídeo"),
    ({"schema": "outro"}, "outro modelo"),
])
def test_pacote_com_falta_nao_fica_pronto(pasta, change, expected):
    mudar(pasta, "pacote.json", **change)
    assert expected in faltas(pasta)


@pytest.mark.parametrize("scenes, expected", [
    ([], "sem a lista de cenas"),
    (None, "sem a lista de cenas"),
    ([REAL | {"licenca": ""}], "cena 1: sem licença"),
    ([GERADA, REAL | {"situacao": "NOT_CONFIRMED"}], "cena 2: sem licença"),
    ([REAL | {"licenca": "CC BY-NC 4.0"}], "proíbe uso comercial"),
    ([REAL | {"autor": ""}], "falta autor"),
    ([REAL | {"pagina": ""}], "falta autor ou endereço"),
])
def test_direitos_vem_do_dossie(pasta, scenes, expected):
    mudar(pasta, "dossie.json", cenas=scenes)
    assert expected in faltas(pasta)


@pytest.mark.parametrize("field", ["canal", "tipo_de_gancho", "nota_do_founder"])
def test_ficha_incompleta_aparece(pasta, field):
    mudar(pasta, "ficha.json", **{field: None})
    assert publish.NA_FICHA[f"falta {field}"] in faltas(pasta)


@pytest.mark.parametrize("name", ["video.mp4", "pacote.json", "dossie.json", "ficha.json"])
def test_arquivo_ausente_nao_quebra(pasta, name):
    (pasta / name).unlink()
    assert f"{name} ausente" in faltas(pasta)
    assert publicar.main(["ensaio", str(pasta), "--enviados", str(pasta / "nada.json")]) == 1


def test_mesmo_video_em_outra_pasta_e_recusado(pasta, tmp_path):
    log = tmp_path / "enviados.json"
    row = {"video_sha256": sha256_file(pasta / "video.mp4"), "canal": "animais", "enviado_em": "2098-12-31"}
    mudar(tmp_path, "enviados.json", schema=publish.ENVIADOS, enviados=[row])
    copy = tmp_path / "copia"
    pasta.rename(copy)
    plan = publish.ensaiar(copy, log)
    assert plan["situacao"] == "RECUSADO" and "já foi enviado em 2098-12-31" in plan["recusa"]
    mudar(tmp_path, "enviados.json", enviados=[row | {"video_sha256": "outro"}])
    assert publish.ensaiar(copy, log)["situacao"] == "PRONTO"


def test_endereco_na_ficha_tambem_recusa(pasta):
    mudar(pasta, "ficha.json", endereco="https://youtu.be/exemplo")
    assert publish.ensaiar(pasta)["situacao"] == "RECUSADO"


@pytest.mark.parametrize("content", ["{", "[]", '{"schema": "outro", "enviados": []}', '{"schema": "biblr.enviados.v1", "enviados": [{}]}'])
def test_registro_ilegivel_recusa(pasta, tmp_path, content):
    log = tmp_path / "enviados.json"
    log.write_text(content, encoding="utf-8")
    assert publish.ensaiar(pasta, log)["situacao"] == "RECUSADO"


def test_pagina_mostra_tudo_e_nao_executa_texto(pasta, tmp_path, capsys):
    mudar(pasta, "pacote.json", descricao="<script>alert(1)</script>")
    assert publicar.main(["ensaio", str(pasta), "--enviados", str(tmp_path / "nada.json")]) == 1
    page = (pasta / "ensaio.html").read_text(encoding="utf-8")
    assert "<script" not in page and "&lt;script&gt;" in page
    for text in ("Nada foi enviado", "animais", "Por que o gato cai em pé?", "data:image/jpeg", "terça, 06/01/2099 às 21:00", "fuso -05:00", "ainda não existe registro"):
        assert text in page
    assert "Nada foi enviado" in capsys.readouterr().out


def test_configuracao_nao_consegue_publicar_direto(tmp_path, cfg):
    mudar(tmp_path, "roteiro.json", titulo="T", descricao_youtube="D")
    cfg["publicacao"]["privacidade"] = "public"
    assert publish.build_metadata(tmp_path, cfg)["status"]["privacyStatus"] == "private"
