"""MVP12, tarefa 5: a pasta do vídeo vira a pasta POSTAR sem IA, e nada sai sem nota 4, conferência e APROVO. Dados inventados."""
import contextlib
import copy
import io
import json
import os
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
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
    monkeypatch.setattr(postar, "HISTORICO", tmp_path / "postados.json")
    monkeypatch.setattr(postar, "INICIO", tmp_path / "inicio.json")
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


def segunda(out):
    return json.loads((out / "nao-mexer" / "capas.json").read_text(encoding="utf-8"))["capas"][1]["texto"]


def test_veto_passa_para_a_proxima_e_horario_trocado_vale(pasta):
    assert rodar(pasta, "nota", "4", "som baixo", "veto", "aceito", "sim", "sim", "sim", "amanhã", "08/01/2099 15:30", "APROVO") == 0
    out = pasta.parent / "drive" / prontas(pasta)[0]
    record = json.loads((out / "nao-mexer" / "ficha.json").read_text(encoding="utf-8"))
    assert record["capa"] == "capa-2.jpg: " + segunda(out) and record["horario"] == "2099-01-08T15:30:00-03:00" and record["o_que_incomodou"] == "som baixo"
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
    (lambda d: d["capas"][2].update(frase="Vem ver o gelo"), "passa de 3 palavras"),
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


# --- Ordem das capas ---------------------------------------------------------------------------------------------------

def test_ordem_vem_da_medida_e_nao_da_preferencia(pasta, tmp_path):
    """A preferida de quem fez tem a letra em cima do personagem: cai para o fim, com aviso."""
    data = copy.deepcopy(DADOS)
    image = Image.new("RGB", (1280, 720), (20, 90, 140))
    ImageDraw.Draw(image).ellipse((40, 60, 660, 660), fill="#8A4FD0")
    image.save(pasta / "arte-2.png")
    data["capas"] = [data["capas"][1], data["capas"][0], data["capas"][2]]
    rows = postagem.fazer_capas(pasta, data, tmp_path, "x")
    assert rows[-1]["preferencia"] == 1 and "a letra passa por cima do personagem" in rows[-1]["avisos"]
    assert [r["capa"] for r in rows] == [1, 2, 3] and pacote.recomendar(rows) == 1
    clean = [r["medido_total"] for r in rows if not r["avisos"]]
    assert clean == sorted(clean, reverse=True) and all(r["pontos"]["total"] is None for r in rows)


def test_preferencia_so_desempata(pasta, tmp_path):
    data = copy.deepcopy(DADOS)
    for cover in data["capas"]:
        cover.update(arte="arte-1.png", frase="Vem ver!", lugar="esquerda")
    assert [r["preferencia"] for r in postagem.fazer_capas(pasta, data, tmp_path, "x")] == [1, 2, 3]


# --- Vídeo repetido ----------------------------------------------------------------------------------------------------

def test_segunda_vez_avisa_e_so_segue_com_a_frase_inteira(pasta, capsys):
    assert rodar(pasta, *CERTO, "APROVO") == 0
    first = (pasta.parent / "drive" / "POSTAR-por-que-o-gelo-boia" / "2-textos.txt").read_bytes()
    capsys.readouterr()
    assert rodar(pasta, "", *CERTO, "APROVO") == 1 and len(prontas(pasta)) == 1
    said = capsys.readouterr().out
    assert "JÁ ESTAR NO CANAL" in said and "06/01/2099 às 10:00" in said and "Montando" not in said and said.count("foi preparado para") == 1
    assert rodar(pasta, "sim") == 1 and len(prontas(pasta)) == 1
    assert rodar(pasta, postar.DE_NOVO, *CERTO, "APROVO") == 0 and len(prontas(pasta)) == 2
    again = pasta.parent / "drive" / "POSTAR-por-que-o-gelo-boia-2" / "COMO-POSTAR.txt"
    assert "PODE JÁ ESTAR NO CANAL" in again.read_text(encoding="utf-8-sig")
    assert (pasta.parent / "drive" / "POSTAR-por-que-o-gelo-boia" / "2-textos.txt").read_bytes() == first


@pytest.mark.parametrize("row, said", [
    ({"canal": "Canal de Teste", "numero": 7, "horario": "2026-12-01T10:00:00-03:00", "endereco": "https://youtu.be/x"}, "está publicado desde 01/12/2026"),
    ({"canal": "canal de teste", "titulo": "Por que o GELO boia", "horario": "2099-02-01T10:00:00-03:00", "endereco": "https://youtu.be/x"}, "está programado para"),
    ({"canal": "Canal de Teste", "numero": 7, "horario": "2026-12-01T10:00:00-03:00"}, "pode estar publicado"),
    ({"canal": "Outro", "video_sha256": "abc"}, "é o mesmo arquivo"),
    ({"canal": "Outro", "numero": 7, "titulo": "Por que o gelo boia?"}, None),
    ({"canal": "Canal de Teste", "numero": 6, "titulo": "Outro"}, None)])
def test_reconhece_repetido_por_arquivo_numero_e_titulo(tmp_path, row, said):
    (tmp_path / "lista.json").write_text(json.dumps({"ja_postados": [row]}), encoding="utf-8")
    found = postagem.repetidos(DADOS, "abc", tmp_path, None, [tmp_path / "lista.json"], datetime(2027, 1, 1, tzinfo=timezone.utc))
    assert (said in found[0]) if said else found == []


def test_reconhece_pela_ficha_com_link(pasta):
    (pasta / "ficha.json").write_text(json.dumps({"canal": "Canal de Teste", "titulo": DADOS["titulos"][0], "endereco": "https://youtu.be/x"}), encoding="utf-8")
    assert rodar(pasta, "") == 1 and prontas(pasta) == []


def test_lista_estragada_para_tudo(pasta, capsys):
    postar.HISTORICO.write_text("{", encoding="utf-8")
    assert rodar(pasta, *CERTO, "APROVO") == 1
    assert "já postados" in capsys.readouterr().out and postar.HISTORICO.read_text(encoding="utf-8") == "{" and prontas(pasta) == []


def test_lugar_nao_pode_ficar_dentro_da_pasta_do_video(pasta):
    (pasta / "prontos").mkdir()
    postar.guardar_destino(str(pasta / "prontos"))
    assert rodar(pasta, *CERTO, "APROVO") == 1 and list((pasta / "prontos").iterdir()) == []


# --- O zip do Windows --------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def zipado(tmp_path_factory):
    """Com um Pillow de mentira: o de verdade do Windows só abre no Windows. A conferência real está em .github/workflows/pacote.yml."""
    import montar_zip_postar

    base = tmp_path_factory.mktemp("zip")
    with zipfile.ZipFile(base / "pillow-1.0-cp313-cp313-win_amd64.whl", "w") as wheel:
        wheel.writestr("PIL/x.py", "")
    with zipfile.ZipFile(base / "tzdata-1-py2.py3-none-any.whl", "w") as wheel:
        wheel.writestr("tzdata/x.py", "")
    montar_zip_postar.montar(base, base / "p.zip")
    with zipfile.ZipFile(base / "p.zip") as package:
        package.extractall(base / "Meus vídeos & programas (1)")
    return base / "Meus vídeos & programas (1)" / "BIBLR-POSTAR"


def test_zip_tem_o_necessario_e_nenhuma_midia(zipado):
    names = [p.relative_to(zipado).as_posix() for p in zipado.rglob("*") if p.is_file()]
    assert sorted(p.name for p in zipado.iterdir()) == ["ABRIR.bat", "LEIA-PRIMEIRO.txt", "ffmpeg", "programa"]
    assert not [n for n in names if Path(n).suffix in (".mp4", ".jpg", ".png", ".wav", ".mp3")] and "programa/inicio.json" not in names
    bat = (zipado / "ABRIR.bat").read_bytes()
    assert bat.isascii() and bat.count(b"\n") == bat.count(b"\r\n")
    assert not [w for w in (b"del ", b"rmdir", b"rd ", b"pip ", b"winget", b"install ", b"runas") if w in bat.lower()]


def abrir(zipado, home, *lines, path=None, pasta=""):
    """O programa como sai do zip, sem o repositório por perto. O Pillow é o deste ambiente."""
    import PIL

    libs = zipado / "programa" / "bibliotecas" / f"cp{sys.version_info[0]}{sys.version_info[1]}"
    libs.mkdir(parents=True, exist_ok=True)
    source = Path(PIL.__file__).parent
    for origin in (source, source.parent / "pillow.libs"):
        if origin.is_dir() and not (libs / origin.name).is_dir():
            shutil.copytree(origin, libs / origin.name, ignore=shutil.ignore_patterns("__pycache__"))      # só o que o zip teria
    env = {"PATH": os.environ["PATH"] if path is None else path, "HOME": str(home), "USERPROFILE": str(home), "BIBLR_SEM_JANELA": "1",
           "BIBLR_PASTA": str(pasta), "BROWSER": "true", "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
    return subprocess.run([sys.executable, "-X", "utf8", "-I", "-B", str(zipado / "programa" / "abrir.py")], cwd=home, env=env,
                          input="\n".join(lines) + "\n", capture_output=True, encoding="utf-8", timeout=180)


@pytest.mark.skipif(sys.platform == "win32", reason="no Windows, pacote.yml testa o ABRIR.bat inteiro")
def test_zip_roda_sozinho_com_espaco_e_acento(zipado, pasta, tmp_path):
    home, folder, place = tmp_path / "casa", tmp_path / "Vídeo do gelo & água (2)", tmp_path / "Saída do Drive"
    home.mkdir()
    place.mkdir()
    shutil.copytree(pasta, folder)
    done = abrir(zipado, home, f'"{folder}"', str(place), *CERTO, "APROVO")
    assert done.returncode == 0, done.stdout + done.stderr
    assert [p.name for p in place.iterdir()] == ["POSTAR-por-que-o-gelo-boia"]
    assert not list((zipado / "programa").rglob("__pycache__"))
    again = abrir(zipado, home, "", pasta=folder)
    assert again.returncode == 1 and "JÁ ESTAR NO CANAL" in again.stdout


def test_sem_ffmpeg_diz_onde_baixar(zipado, tmp_path):
    done = abrir(zipado, tmp_path, path=str(tmp_path))
    assert done.returncode == 1 and "FALTA O FFMPEG" in done.stdout and "https://www.gyan.dev/ffmpeg/builds/" in done.stdout


def test_cancelar_a_janela_para_sem_criar_nada(pasta, monkeypatch):
    monkeypatch.setattr(postar, "escolher_pasta", lambda *_: "")
    with contextlib.redirect_stdout(io.StringIO()) as said:
        assert postar.main([], ask=lambda _: "", show=lambda _: None) == 1
    assert "PAROU" in said.getvalue() and prontas(pasta) == []
