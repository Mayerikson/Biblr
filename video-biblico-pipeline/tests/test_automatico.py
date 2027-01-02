"""MVP13, tarefa 4: do vídeo com nota ao envio privado e agendado. Dados inventados, AVP de mentira em git local, GitHub e YouTube de mentira, sem rede."""
import email
import email.policy
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from test_postagem import DADOS, modelo  # noqa: F401 - `modelo` é fixture

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import automatico  # noqa: E402
import numeros  # noqa: E402
from vbp import envio, publish  # noqa: E402

PASTA = "docs/videos/canal-de-teste/07-gelo"
AGORA = datetime(2098, 12, 1, 12, tzinfo=timezone.utc)
CHAVES = {"AVP_LEITURA": "chave-avp", "YT_CLIENT_ID": "id-google", "YT_CLIENT_SECRET": "segredo-google", "YT_REFRESH_TOKEN": "renovacao-google", "GH_TOKEN": "chave-github"}
PRIVADO = [DADOS["titulos"][0], "gelo", "4,2", "2099", "06/01", "docs/videos", "youtu.be", "final.mp4", *CHAVES.values()]


def git(folder, *args):
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


class Nuvem:
    """GitHub do Biblr e YouTube. Guarda tudo que chegou, para provar o que não chegou."""

    def __init__(self):
        self.releases, self.assets, self.videos, self.chamadas = [], {}, [], []
        self.escopo, self.queda, self.recebido, self.capa, self.sucessos = publish.PERMISSOES[0], None, {}, 200, 0
        self.legenda, self.legendas = 200, []
        self.aprovacoes = [{"state": "approved", "user": {"login": "dono"}, "environments": [{"name": "youtube-envio"}]}]
        self.ambiente = {"protection_rules": [{"type": "required_reviewers", "reviewers": [{}]}], "can_admins_bypass": False,
                         "deployment_branch_policy": {"custom_branch_policies": True}}
        self.ramos = [{"name": "main"}]

    def __call__(self, metodo, url, cabecalhos, corpo=None, limite=60):
        self.chamadas.append((metodo, url))
        sent = corpo.read() if hasattr(corpo, "read") else corpo
        code, headers, answer = self.responder(metodo, url, cabecalhos, sent)
        return code, headers, json.dumps(answer).encode()

    def responder(self, metodo, url, cabecalhos, corpo):
        path = url.split("?")[0]
        if "github.com" in url:
            assert cabecalhos["Authorization"] == "Bearer chave-github"
            if path.endswith("/approvals"):
                return 200, {}, self.aprovacoes
            if path.endswith("/environments/youtube-envio"):
                return (200, {}, self.ambiente) if self.ambiente else (404, {}, {})
            if path.endswith("/deployment-branch-policies"):
                return 200, {}, {"branch_policies": self.ramos}
            if path.endswith("/runs"):
                return 200, {}, {"total_count": self.sucessos}
            if path.endswith("/releases") and metodo == "GET":
                return 200, {}, self.releases
            if path.endswith("/releases"):
                made = json.loads(corpo) | {"id": 1, "upload_url": "https://uploads.github.com/x/assets{?name,label}"}
                self.releases.append(made)
                return 201, {}, made
            if path.endswith("/assets") and metodo == "GET":
                return 200, {}, [{"name": n} for n in self.assets]
            if path.endswith("/assets"):
                name = url.split("name=")[1]
                if name in self.assets:
                    return 422, {}, {}
                self.assets[name] = json.loads(corpo)
                return 201, {}, {}
            if metodo == "PATCH":
                self.releases[0] |= json.loads(corpo)
                return 200, {}, {}
        if path == "https://oauth2.googleapis.com/token":
            return 200, {}, {"access_token": "chave-de-uma-hora", "scope": self.escopo}
        assert cabecalhos["Authorization"] == "Bearer chave-de-uma-hora"
        if path.endswith("/thumbnails/set"):
            return self.capa, {}, {}
        if metodo == "POST" and path.endswith("/upload/youtube/v3/captions"):
            self.legendas.append((cabecalhos["Content-Type"], corpo))
            return self.legenda, {}, {}
        if metodo == "POST" and path.endswith("/upload/youtube/v3/videos"):
            self.pedido = json.loads(corpo)
            return 200, {"location": url + "&upload_id=abc"}, {}
        if metodo == "PUT" and path.endswith("/upload/youtube/v3/videos"):
            self.videos.append(corpo)
            if self.queda:
                raise self.queda
            data = {"id": "abcdefghijk", "status": dict(self.pedido["status"]), "snippet": {"channelTitle": "Canal de Teste"}}
            for part, values in self.recebido.items():
                data[part] |= values
            return 200, {}, data
        raise AssertionError(f"chamada inesperada: {metodo} {url}")

    def motivo(self):
        return self.releases[0]["body"]


@pytest.fixture
def mundo(modelo, tmp_path, monkeypatch):  # noqa: F811
    avp = tmp_path / "avp"
    folder = avp / PASTA
    folder.mkdir(parents=True)
    for path in modelo.iterdir():
        shutil.copyfile(path, folder / path.name)
    (folder / "video.json").write_text(json.dumps(DADOS, ensure_ascii=False), encoding="utf-8")
    (folder / "nota.txt").write_text("4,2\nsom baixo\n", encoding="utf-8")
    git(avp, "init", "-q", "-b", "main")
    git(avp, "config", "uploadpack.allowFilter", "true")
    git(avp, "add", "-A")
    git(avp, "commit", "-qm", "video")
    cloud = Nuvem()
    cloud.avp, cloud.pasta, cloud.tmp, cloud.hora = avp, folder, tmp_path, AGORA
    monkeypatch.setattr(automatico, "origem", lambda: avp.as_uri())
    monkeypatch.setattr(automatico, "relogio", lambda: cloud.hora)
    monkeypatch.setattr(envio, "pedir", cloud)
    for name, value in {"GITHUB_REPOSITORY": "dono/publico", "GITHUB_REPOSITORY_OWNER": "dono", "GITHUB_RUN_ID": "9", "GITHUB_REF": "refs/heads/main",
                        publish.INTERRUPTOR: "LIGADO", "GITHUB_STEP_SUMMARY": str(tmp_path / "resumo.md")}.items():
        monkeypatch.setenv(name, value)
    return cloud


PRONTA = {}      # a página sai sempre igual (test_previa_repete_igual): monta uma vez e copia


def preparar(mundo, name="pagina"):
    """O que o fluxo do AVP faz: monta a página e a guarda na ramificação dela."""
    out = mundo.tmp / name
    if name != "pagina":
        code = automatico.previa(mundo.avp, PASTA, out)
    else:
        if not PRONTA:
            PRONTA["codigo"] = automatico.previa(mundo.avp, PASTA, out)
            PRONTA["arquivos"] = {p.relative_to(out): p.read_bytes() for p in out.rglob("*") if p.is_file()}
        code = PRONTA["codigo"]
        for path, data in PRONTA["arquivos"].items():
            (out / path).parent.mkdir(parents=True, exist_ok=True)
            (out / path).write_bytes(data)
    env = {**os.environ, "GIT_INDEX_FILE": str(mundo.tmp / f"indice-{name}")}
    subprocess.run(["git", "-C", str(mundo.avp), f"--work-tree={out}", "add", "-A", "-f", "."], check=True, env=env, cwd=out)
    tree = subprocess.run(["git", "-C", str(mundo.avp), "write-tree"], check=True, env=env, capture_output=True, text=True).stdout.strip()
    git(mundo.avp, "update-ref", f"refs/heads/conferencia/{code}", git(mundo.avp, "commit-tree", tree, "-m", "pagina"))
    return code


def mudar(mundo, **values):
    (mundo.pasta / "video.json").write_text(json.dumps(DADOS | values, ensure_ascii=False), encoding="utf-8")
    git(mundo.avp, "commit", "-qam", "muda")


def enviar(mundo, code, capfd, monkeypatch):
    for name, value in CHAVES.items():
        monkeypatch.setenv(name, value)
    capfd.readouterr()
    status = automatico.enviar(code)
    said = capfd.readouterr()
    assert said.err == "" and said.out in (f"{code}: deu certo\n", f"{code}: parou\n")      # a tela é pública
    assert not any(name in os.environ for name in CHAVES)
    return status


def test_do_video_com_nota_ao_privado_e_agendado(mundo, capfd, monkeypatch):
    code = preparar(mundo)
    page = (mundo.tmp / "pagina" / "README.md").read_text(encoding="utf-8")
    assert code in page and "4,2" in page and "06/01/2099, às 10:00" in page and "som baixo" in page and "https://exemplo.org/gelo" in page
    assert all((mundo.tmp / "pagina" / n).is_file() for n in re.findall(r'src="([^"]+)"', page))
    assert mundo.chamadas == []
    assert automatico.conferir(code) == 1      # sem chave do GitHub não passa
    monkeypatch.setenv("GH_TOKEN", "chave-github")
    assert automatico.conferir(code) == 0
    assert f"/blob/conferencia/{code}/README.md" in (mundo.tmp / "resumo.md").read_text(encoding="utf-8")
    assert enviar(mundo, code, capfd, monkeypatch) == 0
    assert mundo.videos == [(mundo.pasta / "final.mp4").read_bytes()]
    assert mundo.pedido["status"] == {"privacyStatus": "private", "selfDeclaredMadeForKids": True, "containsSyntheticMedia": True,
                                      "publishAt": "2099-01-06T13:00:00Z"}
    assert mundo.pedido["snippet"]["title"] == DADOS["titulos"][0]
    assert sorted(n.split("-")[0] for n in mundo.assets) == ["dia", "enviado", "titulo", "video"]
    assert mundo.releases[0]["draft"] is True and "DEU CERTO" in mundo.motivo()
    assert mundo.legendas == [] and "suba a legenda à mão" in mundo.motivo()      # a chave de hoje só envia


def test_nada_privado_no_resumo_nem_na_tela(mundo, capfd, monkeypatch):
    code = preparar(mundo)
    monkeypatch.setenv("GH_TOKEN", "chave-github")
    capfd.readouterr()
    automatico.conferir(code)
    enviar_out = capfd.readouterr().out + (mundo.tmp / "resumo.md").read_text(encoding="utf-8")
    assert not [p for p in PRIVADO if p in enviar_out]


def test_previa_repete_igual(mundo):
    assert automatico.previa(mundo.avp, PASTA, mundo.tmp / "a") == automatico.previa(mundo.avp, PASTA, mundo.tmp / "b")


# --- vídeo repetido ---------------------------------------------------------------------------------------------------

def test_mesmo_video_nao_sai_duas_vezes(mundo, capfd, monkeypatch):
    code = preparar(mundo)
    assert enviar(mundo, code, capfd, monkeypatch) == 0
    assert enviar(mundo, code, capfd, monkeypatch) == 1 and "um por dia" in mundo.motivo()
    mundo.hora += timedelta(days=1)
    assert enviar(mundo, code, capfd, monkeypatch) == 1 and "mesmo arquivo" in mundo.motivo()
    assert len(mundo.videos) == 1


def test_mesmo_titulo_com_outro_arquivo_nao_sai(mundo, capfd, monkeypatch):
    assert enviar(mundo, preparar(mundo), capfd, monkeypatch) == 0
    mundo.hora += timedelta(days=1)
    with (mundo.pasta / "final.mp4").open("ab") as file:
        file.write(b"\0" * 16)
    git(mundo.avp, "commit", "-qam", "exporta de novo")
    assert enviar(mundo, preparar(mundo, "outra"), capfd, monkeypatch) == 1 and "este título" in mundo.motivo()
    assert len(mundo.videos) == 1


def test_video_postado_a_mao_para_no_preparo(mundo):
    other = mundo.avp / "docs/videos/canal-de-teste/06-antigo"
    other.mkdir()
    (other / "ficha.json").write_text(json.dumps({"canal": "Canal de Teste", "titulo": DADOS["titulos"][0], "endereco": "https://youtu.be/x"}), encoding="utf-8")
    with pytest.raises(envio.Parou, match="já tem pacote aprovado ou endereço"):
        automatico.previa(mundo.avp, PASTA, mundo.tmp / "p")


def test_duas_execucoes_ao_mesmo_tempo_so_uma_marca(mundo):
    records = []
    for _ in range(2):
        records.append(envio.Registro(envio.GitHub("dono/publico", "chave-github", mundo), automatico.FLUXO))
        records[-1].abrir()
        records[-1].conferir(envio.Registro.marcas("a" * 64, "Título", AGORA))
    records[0].reservar(envio.Registro.marcas("a" * 64, "Título", AGORA), {})
    with pytest.raises(envio.Parou, match="um por dia"):
        records[1].reservar(envio.Registro.marcas("a" * 64, "Título", AGORA), {})


def test_registro_que_sumiu_para(mundo, capfd, monkeypatch):
    mundo.sucessos = 1
    assert enviar(mundo, preparar(mundo), capfd, monkeypatch) == 1
    assert mundo.videos == [] and mundo.releases == []


# --- nota -------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text, said", [("3,9", "abaixo de 4"), ("3.99", "abaixo de 4"), ("", "precisa ser a nota"), ("5,1", "precisa ser a nota"), ("ótimo", "precisa ser a nota")])
def test_nota_baixa_ou_ausente_para_no_preparo(mundo, text, said):
    (mundo.pasta / "nota.txt").write_text(text, encoding="utf-8")
    with pytest.raises(envio.Parou, match=said):
        automatico.previa(mundo.avp, PASTA, mundo.tmp / "p")
    assert not (mundo.tmp / "p").exists()


def test_nota_que_cai_para_3_9_depois_da_conferencia(mundo, capfd, monkeypatch):
    code = preparar(mundo)
    (mundo.pasta / "nota.txt").write_text("3,9", encoding="utf-8")
    git(mundo.avp, "commit", "-qam", "nota")
    assert enviar(mundo, code, capfd, monkeypatch) == 1 and "abaixo de 4" in mundo.motivo()
    assert mundo.videos == []


# --- pacote alterado depois da conferência ----------------------------------------------------------------------------

@pytest.mark.parametrize("change", ["titulo", "data", "video", "capa", "sobra"])
def test_pacote_alterado_depois_da_conferencia(mundo, capfd, monkeypatch, change):
    code = preparar(mundo)
    if change == "titulo":
        mudar(mundo, titulos=["Gelo boia mesmo assim?", *DADOS["titulos"][1:]])
    elif change == "data":
        mudar(mundo, horario="2099-01-07T10:00:00-03:00")
    else:
        name = {"video": "final.mp4", "capa": "arte-1.png", "sobra": "novo.txt"}[change]
        with (mundo.pasta / name).open("ab") as file:
            file.write(b"\0" * 8)
        git(mundo.avp, "add", "-A")
        git(mundo.avp, "commit", "-qm", "muda")
    assert enviar(mundo, code, capfd, monkeypatch) == 1 and "mudou depois" in mundo.motivo()
    assert mundo.videos == [] and mundo.assets == {}


def test_pagina_trocada_depois_de_pronta(mundo, capfd, monkeypatch):
    code = preparar(mundo)
    git(mundo.avp, "checkout", "-q", f"conferencia/{code}")
    (mundo.avp / "README.md").write_text("outra coisa", encoding="utf-8")
    git(mundo.avp, "commit", "-qam", "troca")
    git(mundo.avp, "checkout", "-q", "main")
    assert enviar(mundo, code, capfd, monkeypatch) == 1 and "mudou depois" in mundo.motivo()
    assert mundo.videos == []


# --- data vencida -----------------------------------------------------------------------------------------------------

def test_data_vencida_para_no_preparo(mundo):
    mudar(mundo, horario="2026-01-06T10:00:00-03:00")
    with pytest.raises(envio.Parou, match="já passou"):
        automatico.previa(mundo.avp, PASTA, mundo.tmp / "p")


@pytest.mark.parametrize("before", [timedelta(minutes=59), timedelta(0), timedelta(days=-2)])
def test_data_que_vence_enquanto_espera_o_approve(mundo, capfd, monkeypatch, before):
    code = preparar(mundo)
    mundo.hora = datetime(2099, 1, 6, 13, tzinfo=timezone.utc) - before
    assert enviar(mundo, code, capfd, monkeypatch) == 1 and "já passou" in mundo.motivo()
    assert mundo.videos == [] and mundo.assets == {}


def test_data_que_vence_logo_antes_de_enviar(mundo, tmp_path):
    (tmp_path / "v").write_bytes(b"v")
    record = envio.Registro(envio.GitHub("dono/publico", "chave-github", mundo), automatico.FLUXO)
    clock = iter([AGORA, AGORA + timedelta(hours=2)])
    data = {"snippet": {"title": "t"}, "status": {"privacyStatus": "private", "publishAt": (AGORA + timedelta(hours=2)).isoformat()}}
    with pytest.raises(envio.Parou, match="já passou"):
        envio.enviar(mundo, record, ("a", "b", "c"), tmp_path / "v", tmp_path / "v", tmp_path / "v", "a" * 64, data, "c", "x", lambda: next(clock))
    assert mundo.videos == []


# --- queda no meio do envio -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("queda", [ConnectionResetError("caiu"), TimeoutError("demorou")])
def test_queda_no_meio_nao_envia_de_novo(mundo, capfd, monkeypatch, queda):
    code = preparar(mundo)
    mundo.queda = queda
    assert enviar(mundo, code, capfd, monkeypatch) == 1 and "pode ter chegado" in mundo.motivo()
    assert sorted(n.split("-")[0] for n in mundo.assets) == ["dia", "titulo", "video"]
    mundo.queda = None
    mundo.hora += timedelta(days=1)
    assert enviar(mundo, code, capfd, monkeypatch) == 1 and "houve uma tentativa" in mundo.motivo()
    assert len(mundo.videos) == 1


# --- travas -----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("change, said", [
    ({"aprovacoes": []}, None), ({"aprovacoes": [{"state": "rejected", "user": {"login": "dono"}, "environments": [{"name": "youtube-envio"}]}]}, None),
    ({"aprovacoes": [{"state": "approved", "user": {"login": "outro"}, "environments": [{"name": "youtube-envio"}]}]}, None),
    ({"escopo": publish.PERMISSOES[0] + " https://www.googleapis.com/auth/youtube"}, "exatamente a permissão"),
    ({"escopo": envio.PERMISSAO_LEGENDA}, "exatamente a permissão"), ({"escopo": ""}, "exatamente a permissão")])
def test_sem_approve_ou_com_permissao_demais_nada_sai(mundo, capfd, monkeypatch, change, said):
    code = preparar(mundo)
    vars(mundo).update(change)
    assert enviar(mundo, code, capfd, monkeypatch) == 1
    assert mundo.videos == [] and mundo.assets == {}
    assert said is None or said in mundo.motivo()


@pytest.mark.parametrize("change", [
    {"ambiente": None}, {"ambiente": {"protection_rules": [], "can_admins_bypass": False, "deployment_branch_policy": {"custom_branch_policies": True}}},
    {"ambiente": {"protection_rules": [{"type": "required_reviewers", "reviewers": [{}]}], "can_admins_bypass": True, "deployment_branch_policy": {"custom_branch_policies": True}}},
    {"ambiente": {"protection_rules": [{"type": "required_reviewers", "reviewers": [{}]}], "can_admins_bypass": False, "deployment_branch_policy": None}},
    {"ramos": [{"name": "main"}, {"name": "*"}]}])
def test_ambiente_sem_trava_para_antes_do_approve(mundo, capfd, monkeypatch, change):
    monkeypatch.setenv("GH_TOKEN", "chave-github")
    vars(mundo).update(change)
    assert automatico.conferir("a" * 16) == 1 and capfd.readouterr().out == "parou\n"


def test_desligado_e_fora_da_main(mundo, capfd, monkeypatch):
    monkeypatch.setenv("GH_TOKEN", "chave-github")
    monkeypatch.setenv("GITHUB_REF", "refs/heads/outra")
    assert automatico.conferir("a" * 16) == 1
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    monkeypatch.delenv(publish.INTERRUPTOR)
    assert automatico.conferir("a" * 16) == 1
    code = preparar(mundo)
    assert enviar(mundo, code, capfd, monkeypatch) == 1 and mundo.videos == []


@pytest.mark.parametrize("got, said", [({"status": {"privacyStatus": "public"}}, "NÃO ficou privado"), ({"status": {"publishAt": None}}, "data agendada"),
                                       ({"snippet": {"channelTitle": "Outro"}}, "canal não é")])
def test_youtube_guardou_diferente_avisa(mundo, capfd, monkeypatch, got, said):
    mundo.recebido = got
    assert enviar(mundo, preparar(mundo), capfd, monkeypatch) == 1 and said in mundo.motivo()
    assert any(n.startswith("enviado-") for n in mundo.assets)


def test_legenda_sobe_quando_a_chave_permite(mundo, capfd, monkeypatch):
    mundo.escopo = f"{publish.PERMISSOES[0]} {envio.PERMISSAO_LEGENDA}"
    assert enviar(mundo, preparar(mundo), capfd, monkeypatch) == 0 and "A legenda subiu junto" in mundo.motivo()
    [(kind, body)] = mundo.legendas
    message = email.message_from_bytes(b"Content-Type: " + kind.encode() + b"\r\n\r\n" + body, policy=email.policy.HTTP)
    about, text = message.iter_parts()
    assert json.loads(about.get_payload(decode=True))["snippet"] == {"videoId": "abcdefghijk", "language": "pt-BR", "name": "", "isDraft": False}
    source = mundo.pasta / DADOS["arquivos"]["legenda"]
    assert text.get_payload(decode=True).decode("utf-8-sig").split() == source.read_text(encoding="utf-8-sig").split()
    assert {m for m, _ in mundo.chamadas if m not in ("GET", "POST", "PATCH")} == {"PUT"}      # o PUT é o vídeo; nada é apagado


def test_legenda_que_falha_avisa_e_nao_reenvia(mundo, capfd, monkeypatch):
    mundo.escopo, mundo.legenda = f"{publish.PERMISSOES[0]} {envio.PERMISSAO_LEGENDA}", 403
    assert enviar(mundo, preparar(mundo), capfd, monkeypatch) == 1 and "a legenda não entrou" in mundo.motivo()
    assert len(mundo.videos) == len(mundo.legendas) == 1


def test_capa_que_falha_avisa_e_nao_reenvia(mundo, capfd, monkeypatch):
    mundo.capa = 403
    assert enviar(mundo, preparar(mundo), capfd, monkeypatch) == 1 and "capa não entrou" in mundo.motivo()
    assert len(mundo.videos) == 1


def test_pergunta_nova_do_postar_fica_sem_resposta():
    with pytest.raises(EOFError):
        automatico.respostas("4", "")("7. Pergunta nova?")


@pytest.mark.parametrize("pasta", ["docs/outra", "docs/videos/../../x", "/etc", "docs/videos/nao-existe"])
def test_pasta_fora_do_lugar(mundo, pasta):
    with pytest.raises(envio.Parou):
        automatico.pasta_do_video(mundo.avp, pasta)


# --- o fluxo público ---------------------------------------------------------------------------------------------------

def test_fluxo_publico_so_da_chave_depois_do_approve():
    text = (ROOT.parent / ".github/workflows/enviar-video.yml").read_text(encoding="utf-8")
    before, after = text.split("\n  enviar:\n")
    assert "secrets." not in before and "environment: youtube-envio" in after and "github.ref == 'refs/heads/main'" in after
    assert "upload-artifact" not in text and "gh release" not in text
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    assert not re.search(r"run:.*\$\{\{", code) and re.findall(r"^on:\n  (\w+):", code, re.M) == ["workflow_dispatch"]


def test_etapa_antes_do_approve_roda_sem_pillow():
    code = "import sys; sys.modules['PIL'] = None; sys.path.insert(0, 'scripts'); import automatico, numeros"
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, check=True)


# --- números do canal -------------------------------------------------------------------------------------------------

def canal_de_mentira(metodo, url, cabecalhos, corpo=None, limite=60):
    assert metodo == "GET"
    if "/channels" in url:
        data = {"items": [{"snippet": {"title": "Canal"}, "contentDetails": {"relatedPlaylists": {"uploads": "UU"}}}]}
    elif "/playlistItems" in url:
        data = {"items": [{"contentDetails": {"videoId": v}} for v in ("velho", "novo", "oculto")]}
    elif "/videos" in url:
        data = {"items": [{"id": i, "snippet": {"title": f"{i} | x", "publishedAt": d}, "status": {"privacyStatus": p}, "contentDetails": {"duration": "PT1M"}}
                          for i, d, p in (("velho", "2027-01-05T13:00:00Z", "public"), ("novo", "2027-01-18T13:00:00Z", "public"), ("oculto", "2027-01-05T13:00:00Z", "private"))]}
    elif "elapsedVideoTimeRatio" in url:
        assert "velho" in url and "audienceWatchRatio" in url
        data = {"rows": [[p / 100, 1 if p < 10 else .5] for p in range(1, 101)]}
    else:
        assert "startDate=2027-01-05&endDate=2027-01-11" in url and "velho" in url
        data = {"columnHeaders": [{"name": "views"}, {"name": "averageViewPercentage"}], "rows": [[120, 61.25]]}
    return 200, {}, json.dumps(data).encode()


def test_numeros_so_de_janela_fechada_e_desconhecido_nao_vira_zero():
    data = numeros.ler(canal_de_mentira, "k", datetime(2027, 1, 20).date())
    assert [v["titulo"] for v in data["videos"]] == ["velho | x", "novo | x"]
    assert data["videos"][0]["7d"]["views"] == 120 and data["videos"][0]["7d"]["likes"] is None and data["videos"][0]["28d"] is None
    body = numeros.texto(data, AGORA)
    assert "| velho / x | 120 | não informado | 61,2 |" in body and "Ainda não fechou: 2" in body
    assert "\nREMEDIO: 2\n" in body and "até os 10 segundos. Visto em: velho / x" in body


def curva(*pontos):
    """Liga os pontos (parte do vídeo, quanto assiste) com retas."""
    out = []
    for p in range(1, 101):
        (a, x), (b, y) = next((i, f) for i, f in zip(pontos, pontos[1:]) if i[0] <= p / 100 <= f[0])
        out.append((p / 100, x + (y - x) * (p / 100 - a) / (b - a)))
    return out


@pytest.mark.parametrize("pontos, dura, esperado", [
    ([(0, 1), (.1, .5), (1, .4)], 60, 2),
    ([(0, 1), (.16, .8), (.5, .4), (1, .35)], 60, 3),
    ([(0, 1), (.1, .8), (.6, .75), (.62, .5), (1, .45)], 300, 4),
    ([(0, 1), (.03, .8), (1, .1)], 355, 5),
    ([(0, 1), (.2, .85), (.86, .7), (.94, .4), (1, .35)], 60, 6),
    ([(0, 1), (.2, .85), (1, .6)], 60, 8),
    ([(0, 1), (1, .8)], 20, 8),
])
def test_cada_queda_leva_ao_remedio_da_tabela(pontos, dura, esperado):
    numero, onde = numeros.sintoma(curva(*pontos), dura)
    assert numero == esperado and (onde is not None) == (esperado == 4)
    assert esperado in numeros.SINTOMAS


def test_remedio_pede_numeros_e_fica_com_o_mais_comum():
    assert numeros.remedio([{"titulo": "a", "publicado": 1}])["numero"] == numeros.PADRAO
    v = [{"titulo": str(i), "publicado": i, "sintoma": (s, None)} for i, s in enumerate((5, 5, 5, 3, 3, 2))]
    assert numeros.remedio(v)["numero"] == 3      # só os três últimos contam
    assert numeros.remedio(v[:1] + v[-1:])["numero"] == 2      # empate: o mais novo


def test_sem_curva_os_outros_numeros_continuam():
    def sem(metodo, url, *resto, **k):
        return (400, {}, b"{}") if "elapsedVideoTimeRatio" in url else canal_de_mentira(metodo, url, *resto, **k)
    body = numeros.texto(numeros.ler(sem, "k", datetime(2027, 1, 20).date()), AGORA)
    assert "| velho / x | 120 |" in body and "REMEDIO: 2" in body and "não entregou a curva" in body


@pytest.mark.parametrize("iso, total", [("PT59S", 59), ("PT5M55S", 355), ("PT1H2M", 3720), ("", 0)])
def test_duracao_do_youtube(iso, total):
    assert numeros.segundos(iso) == total


def test_numeros_nao_ficam_em_repositorio_publico():
    with pytest.raises(envio.Parou, match="não é privado"):
        numeros.guardar(envio.GitHub("a/b", "k", lambda *a: (200, {}, b'{"private": false}')), "x")


def test_numeros_sem_chave_para_sem_rede(monkeypatch, capsys):
    monkeypatch.setattr(envio, "pedir", lambda *a: pytest.fail("usou a rede"))
    monkeypatch.delenv("YT_REFRESH_TOKEN", raising=False)
    assert numeros.main() == 1 and "não foi ligada" in capsys.readouterr().out
