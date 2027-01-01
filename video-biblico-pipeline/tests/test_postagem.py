"""MVP12, tarefa 5: a pasta do vídeo vira a pasta POSTAR sem IA, e nada sai sem nota 4, conferência e APROVO. Dados inventados."""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import postar  # noqa: E402
from vbp import pacote, postagem  # noqa: E402

FALAS = ["Por que o gelo boia? Vem ver!", "O gelo ocupa mais espaço que a água."]
SRT = "1\n00:00:00,200 --> 00:00:01,800\nPor que o gelo boia? Vem ver!\n\n2\n00:00:02,200 --> 00:00:03,800\nO gelo ocupa mais\nespaço que a água.\n"
DADOS = {
    "schema": "biblr.video.v1", "canal": "Canal de Teste", "numero": 7, "tema": "gelo", "idioma": "pt-BR", "metodo": "desenho de teste",
    "estilo_visual": "formas simples", "gancho": "Por que o gelo boia?", "tipo_de_gancho": "pergunta", "horario": "2099-01-06T10:00:00-03:00",
    "arquivos": {"video": "final.mp4", "legenda": "final.srt"}, "personagem": {"nome": "Bolinha", "cor": "#8A4FD0"},
    "titulos": ["Por que o gelo boia?", "O gelo boia mesmo?", "Gelo na água: por quê?"],
    "cenas": [{"fala": FALAS[0], "descricao": "Gelo", "inicio": 0, "fim": 2}, {"fala": FALAS[1], "descricao": "Água", "inicio": 2, "fim": 4}],
    "fatos": [{"afirmacao": "O gelo é menos denso", "falas": [2], "fontes": [{"nome": "Fonte A", "endereco": "https://exemplo.org/gelo"}]}],
    "fontes_lidas_em": "2026-12-31",
    "capas": [{"arte": f"arte-{n}.png", "frase": f, "prova": p, "lugar": l, "motivo": "teste"} for n, f, p, l in (
        (1, "Gelo boia?", "o gelo boia", "alto"), (2, "Mais espaço?", "ocupa mais espaço", "esquerda"), (3, "Vem ver!", "Vem ver", "esquerda"))],
    "descricao": {"texto": ["Um teste sobre gelo."], "pergunta": "o que mais boia?"}, "palavras_chave": ["gelo"], "hashtags": ["#Gelo"],
    "creditos": {"voz": {"nome": "Voz", "credito": "Voz artificial: Voz", "licenca": "livre"},
                 "desenhos": {"credito": "Desenhos: Teste", "autor": "Teste", "licenca": "próprio", "ferramenta": "Teste"},
                 "som": {"credito": "Som: Teste", "licenca": "próprio"}}}


def personagem(size=(1280, 720)):
    image = Image.new("RGB", size, (20, 90, 140))
    draw, (w, h) = ImageDraw.Draw(image), size
    draw.ellipse((w * .5, h * .2, w * .85, h * .9), fill="#8A4FD0")
    for x in (.59, .69):
        draw.ellipse((w * x, h * .4, w * (x + .07), h * .53), fill="white")
        draw.ellipse((w * (x + .02), h * .43, w * (x + .05), h * .49), fill="black")
    return image


@pytest.fixture(scope="module")
def modelo(tmp_path_factory):
    folder = tmp_path_factory.mktemp("modelo")
    personagem().save(folder / "q.png")
    subprocess.run(["ffmpeg", "-v", "error", "-loop", "1", "-i", str(folder / "q.png"), "-t", "4", "-r", "6", "-vf", "scale=640:360",
                    "-pix_fmt", "yuv420p", str(folder / "final.mp4")], check=True)
    (folder / "q.png").unlink()
    for n in (1, 2, 3):
        personagem().rotate(n * 2).save(folder / f"arte-{n}.png")
    (folder / "final.srt").write_text(SRT, encoding="utf-8")
    return folder


@pytest.fixture
def pasta(modelo, tmp_path, monkeypatch):
    folder = tmp_path / "video"
    folder.mkdir()
    for path in modelo.iterdir():
        (folder / path.name).write_bytes(path.read_bytes())
    gravar(folder, DADOS)
    (tmp_path / "drive").mkdir()
    monkeypatch.setattr(postar, "AJUSTES", tmp_path / "ajustes.json")
    postar.guardar_destino(str(tmp_path / "drive"))
    return folder


def gravar(folder, data):
    (folder / "video.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def rodar(folder, *answers):
    left = iter(answers)

    def ask(_):
        try:
            return next(left)
        except StopIteration:
            raise EOFError from None
    return postar.main([str(folder)], ask=ask, show=lambda _: None)


def prontas(folder):
    return sorted(p.name for p in (folder.parent / "drive").iterdir())


CERTO = ("4,2", "", "aceito", "sim", "sim", "sim", "aceito")


def test_do_comeco_ao_aprovo(pasta):
    before = {p.name: p.read_bytes() for p in pasta.iterdir()}
    assert rodar(pasta, *CERTO, "APROVO") == 0
    out = pasta.parent / "drive" / "POSTAR-por-que-o-gelo-boia"
    assert sorted(p.name for p in out.iterdir()) == ["1-video.mp4", "2-textos.txt", "3-capa.jpg", "4-legendas.srt", "COMO-POSTAR.txt", "nao-mexer"]
    assert (out / "1-video.mp4").read_bytes() == before["final.mp4"] and (out / "4-legendas.srt").read_bytes() == before["final.srt"]
    text = (out / "2-textos.txt").read_text(encoding="utf-8-sig")
    assert postagem.AVISO_AOS_PAIS in text and "https://exemplo.org/gelo" in text and "06/01/2099, às 10:00" in text
    inner = {n: json.loads((out / "nao-mexer" / n).read_text(encoding="utf-8")) for n in ("pacote.json", "ficha.json", "ensaio.json", "dossie.json")}
    assert inner["pacote.json"]["infantil"] is True and inner["pacote.json"]["aviso_ia"] is True and inner["pacote.json"]["aprovado_em"]
    assert inner["ficha.json"]["nota_do_founder"] == 4.2 and inner["ensaio.json"]["situacao"] == "PRONTO"
    assert {p.name: p.read_bytes() for p in pasta.iterdir()} == before      # a pasta do vídeo só é lida


@pytest.mark.parametrize("answers", [
    ("3,9",), (*CERTO, "aprovo"), (*CERTO, "sim"), CERTO, ("4", "", "aceito", "não"), ("4", "", "aceito", "sim", "não"),
    ("4", "", "aceito", "sim", "sim", "não"), ("4", "", "veto", "veto", "veto")])
def test_sem_nota_conferencia_ou_aprovo_nao_sai_pasta(pasta, answers):
    assert rodar(pasta, *answers) == 1
    assert prontas(pasta) == []


def test_nunca_mexe_em_pasta_que_ja_existe(pasta):
    old = pasta.parent / "drive" / "POSTAR-por-que-o-gelo-boia"
    old.mkdir()
    (old / "2-textos.txt").write_text("meu", encoding="utf-8")
    assert rodar(pasta, *CERTO, "APROVO") == 0
    assert [p.name for p in old.iterdir()] == ["2-textos.txt"] and (old / "2-textos.txt").read_text(encoding="utf-8") == "meu"
    assert prontas(pasta) == [old.name, old.name + "-2"]


def test_veto_passa_para_a_proxima_e_horario_trocado_vale(pasta):
    assert rodar(pasta, "nota", "4", "som baixo", "veto", "aceito", "sim", "sim", "sim", "amanhã", "08/01/2099 15:30", "APROVO") == 0
    out = pasta.parent / "drive" / prontas(pasta)[0]
    record = json.loads((out / "nao-mexer" / "ficha.json").read_text(encoding="utf-8"))
    assert record["capa"] == "capa-2.jpg: Mais espaço?" and record["horario"] == "2099-01-08T15:30:00-03:00" and record["o_que_incomodou"] == "som baixo"
    assert (out / "3-capa.jpg").read_bytes() == (out / "nao-mexer" / "capa-2.jpg").read_bytes()
    assert "08/01/2099" in (out / "COMO-POSTAR.txt").read_text(encoding="utf-8-sig")


def montado(pasta, tmp_path):
    out, work = tmp_path / "out", tmp_path / "work"
    out.mkdir()
    work.mkdir()
    return out, postagem.montar(pasta, out, work)


def test_travas_valem_tambem_fora_das_perguntas(pasta, tmp_path):
    """scripts/pacote.py aprovar não serve de atalho: cada pergunta sem resposta impede."""
    out, done = montado(pasta, tmp_path)
    with pytest.raises(ValueError, match="aprovado"):
        postagem.entregar(out, tmp_path / "drive", done["dados"])
    postagem.dar_nota(out, "3,5")
    for item in (postagem.OLHOS, postagem.BRACOS, postagem.FATOS):
        postagem.confirmar(out, item)
    postagem.aceitar_horario(out)
    now = pacote.conferir(out)
    assert len(now["impede"]) == 1 and "abaixo de 4" in now["impede"][0]
    with pytest.raises(ValueError):
        pacote.aprovar(out, now["codigo"])
    postagem.vetar_capa(out)      # capa nova: olhos e braços de novo
    assert {postagem.OLHOS, postagem.BRACOS, pacote.CONFERIR_CAPA} <= set(json.loads((out / "pacote.json").read_text(encoding="utf-8"))["pendencias"])


def test_amplia_olhos_e_corpo(pasta, tmp_path):
    out, done = montado(pasta, tmp_path)
    shots = done["imagens"]
    assert shots["com_olhos"] == shots["quadros"] > 5 and len(shots["bracos"]) == 2 and len(shots["capas"]) == 6
    assert not any("não achei" in s["legenda"] for s in shots["capas"])
    assert all((out / "imagens" / s["arquivo"]).is_file() for k in ("olhos", "bracos", "capas") for s in shots[k])


def test_diz_quando_nao_acha_o_personagem():
    found = postagem.olhar(Image.new("RGB", (1280, 720), (20, 90, 140)), "#8A4FD0")
    assert found["olhos"] is None and found["corpo"] is None


@pytest.mark.parametrize("campo", [c[0] for c in postagem.CAMPOS if c[1] != "opcional"])
def test_campo_vazio_para_e_diz_qual(tmp_path, campo):
    data = copy.deepcopy(DADOS)
    at, parts = data, campo.split(".")
    for part in parts[:-1]:
        at = at[part.removesuffix("[]")]
        at = at[0] if part.endswith("[]") else at
    at[parts[-1]] = [] if isinstance(at[parts[-1]], list) else ""
    gravar(tmp_path, data)
    with pytest.raises(postagem.Parou) as error:
        postagem.ler(tmp_path)
    assert len(error.value.itens) == 1 and error.value.itens[0].startswith("Falta") and parts[-1] in error.value.itens[0]


def test_modelo_vazio_tem_todos_os_campos_e_nada_sobrando(tmp_path):
    (tmp_path / "video.json").write_text((ROOT / "docs/produto/modelo-video.json").read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(postagem.Parou) as error:
        postagem.ler(tmp_path)
    assert all(i.startswith("Falta") for i in error.value.itens)
    guide = (ROOT / "docs/produto/PREENCHER-VIDEO.md").read_text(encoding="utf-8")
    assert all(c[0].split(".")[-1].removesuffix("[]") in guide for c in postagem.CAMPOS)


@pytest.mark.parametrize("mudar, aviso", [
    (lambda d: d["cenas"][1].update(fala="O gelo ocupa menos espaço que a água."), "legenda"),
    (lambda d: d["capas"][0].update(prova="frase que ninguém disse"), "prova da capa 1"),
    (lambda d: d["capas"][1].update(frase="Nunca afunda"), "capa 2"),
    (lambda d: d["capas"][2].update(arte="../fora.png"), "fora.png"),
    (lambda d: d["cenas"][1].update(fim=9), "depois do fim"),
    (lambda d: d["fatos"][0].update(falas=[5]), "fala que não existe"),
    (lambda d: d["fatos"][0]["fontes"][0].update(endereco="http://exemplo.org"), "https"),
    (lambda d: d["titulos"].pop(), "três títulos"),
    (lambda d: d.update(titulo="x"), "Não conheço"),
    (lambda d: d.update(horario="2099-01-06T10:00:00"), "formato certo")])
def test_dado_errado_para_antes_de_montar(pasta, capsys, mudar, aviso):
    data = copy.deepcopy(DADOS)
    mudar(data)
    gravar(pasta, data)
    (pasta.parent / "fora.png").write_bytes((pasta / "arte-1.png").read_bytes())
    assert rodar(pasta, *CERTO, "APROVO") == 1
    assert aviso in capsys.readouterr().out and prontas(pasta) == []


def test_previa_tem_outro_nome(pasta, tmp_path):
    place = tmp_path / "previas"
    place.mkdir()
    assert postar.main([str(pasta), "--previa", str(place)]) == 0
    out = next(place.iterdir())
    assert out.name.startswith("AINDA-NAO-POSTAR") and "AINDA NÃO POSTE" in (out / "COMO-POSTAR.txt").read_text(encoding="utf-8-sig")


def test_destino_nao_pode_ser_repositorio(tmp_path, monkeypatch):
    monkeypatch.setattr(postar, "AJUSTES", tmp_path / "ajustes.json")
    with pytest.raises(ValueError, match="repositório"):
        postar.guardar_destino(str(ROOT))
    assert not (tmp_path / "ajustes.json").exists()
