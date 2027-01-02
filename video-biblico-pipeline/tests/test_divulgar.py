"""O Reel no Buffer, com Buffer de mentira e sem rede."""
import json
from datetime import datetime, timezone

import pytest
from test_automatico import AGORA, CHAVES, git, mundo, preparar  # noqa: F401 - `mundo` é fixture
from test_postagem import modelo  # noqa: F401 - fixture usada por `mundo`

import automatico
from vbp import divulgar, envio

TEXTO = "Por que o gelo boia? 🧊\nProcure no YouTube."


def canal(nome, rede, tipo):
    return {"id": nome, "service": rede, "type": tipo, "isDisconnected": False, "isLocked": False, "isQueuePaused": False}


class Buffer:
    """Fica na frente da nuvem do test_automatico: responde só pelo Buffer."""

    def __init__(self, cloud):
        self.cloud, self.posts, self.arquivos, self.ordem = cloud, [], [], []
        self.canais = [canal("ig", "instagram", "business")]
        self.resposta, self.envio, self.por_canal = None, 201, {}

    def __call__(self, metodo, url, cabecalhos, corpo=None, limite=60):
        if "buffer.com" not in url:
            return self.cloud(metodo, url, cabecalhos, corpo, limite)
        assert cabecalhos["Authorization"] == "Bearer chave-buffer" and metodo == "POST"
        assert self.cloud.videos      # nunca antes do YouTube
        if url == divulgar.ARQUIVOS:
            self.arquivos.append(corpo)
            return self.envio, {}, json.dumps({"id": "arq", "status": "ready"}).encode()
        sent = json.loads(corpo)
        if sent["query"] == divulgar.CONTA:
            data = {"account": {"organizations": [{"id": "org"}]}}
        elif sent["query"] == divulgar.CANAIS:
            data = {"channels": self.canais}
        else:
            self.posts.append(sent["variables"]["input"])
            answer = self.por_canal.get(self.posts[-1]["channelId"], self.resposta)
            if isinstance(answer, Exception):
                raise answer
            data = {"createPost": answer or {"post": {"id": "p", "status": "scheduled", "dueAt": sent["variables"]["input"]["dueAt"]}}}
        return 200, {}, json.dumps({"data": data}).encode()


@pytest.fixture
def reel(mundo, monkeypatch):  # noqa: F811
    (mundo.pasta / "reel.mp4").write_bytes(b"video do reel")
    (mundo.pasta / "reel.txt").write_text(TEXTO, encoding="utf-8")
    git(mundo.avp, "add", "-A")
    git(mundo.avp, "commit", "-qm", "reel")
    buffer = Buffer(mundo)
    buffer.code = preparar(mundo, "com-reel")
    monkeypatch.setattr(envio, "pedir", buffer)
    return buffer


def enviar(buffer, capfd, monkeypatch, chave="chave-buffer"):
    for name, value in {**CHAVES, "BUFFER_CHAVE": chave}.items():
        monkeypatch.setenv(name, value)
    capfd.readouterr()
    status = automatico.enviar(buffer.code)
    said = capfd.readouterr()
    assert said.err == "" and said.out in (f"{buffer.code}: deu certo\n", f"{buffer.code}: parou\n")
    assert "BUFFER_CHAVE" not in automatico.os.environ
    return status


def test_um_approve_agenda_os_dois(reel, capfd, monkeypatch):
    page = (reel.cloud.tmp / "com-reel" / "README.md").read_text(encoding="utf-8")
    assert "06/01/2099, às 10:15" in page and TEXTO in page and "/reel.mp4" in page and "autorização do Reel" in page
    assert enviar(reel, capfd, monkeypatch) == 0
    assert reel.arquivos == [b"video do reel"] and len(reel.posts) == 1
    post = reel.posts[0]
    assert post["mode"] == "customScheduled" and post["schedulingType"] == "automatic" and post["dueAt"] == "2099-01-06T13:15:00.000Z"
    assert post["text"] == TEXTO and post["channelId"] == "ig" and post["metadata"]["instagram"] == {"type": "reel", "shouldShareToFeed": True, "isAiGenerated": True}
    assert "DEU CERTO" in reel.cloud.motivo() and "Reel agendado para 06/01/2099 10:15: Instagram" in reel.cloud.motivo()
    assert enviar(reel, capfd, monkeypatch) == 1 and len(reel.posts) == 1      # repetir não duplica


def test_sem_chave_o_video_sai_e_avisa(reel, capfd, monkeypatch):
    assert enviar(reel, capfd, monkeypatch, "") == 1
    assert len(reel.cloud.videos) == 1 and not reel.posts
    assert "DEU CERTO" in reel.cloud.motivo() and "REEL NÃO CONFIRMADO: falta a chave BUFFER_CHAVE" in reel.cloud.motivo()


def test_um_approve_agenda_nas_tres_redes(reel, capfd, monkeypatch):
    reel.canais += [canal("fb", "facebook", "page"), canal("tt", "tiktok", "account"), canal("x", "twitter", "profile")]
    assert enviar(reel, capfd, monkeypatch) == 0
    assert len(reel.arquivos) == 1      # o vídeo sobe uma vez só
    assert {p["channelId"]: p["metadata"] for p in reel.posts} == {
        "ig": {"instagram": {"type": "reel", "shouldShareToFeed": True, "isAiGenerated": True}},
        "fb": {"facebook": {"type": "reel"}}, "tt": {"tiktok": {"isAiGenerated": True}}}
    assert {(p["text"], p["dueAt"], p["mode"]) for p in reel.posts} == {(TEXTO, "2099-01-06T13:15:00.000Z", "customScheduled")}
    assert "10:15: Instagram, Facebook, TikTok" in reel.cloud.motivo()
    assert enviar(reel, capfd, monkeypatch) == 1 and len(reel.posts) == 3      # repetir não duplica


@pytest.mark.parametrize("change, posts, said", [
    (lambda b: b.por_canal.update(fb={"message": "limite"}), 3, "Facebook: o Buffer recusou o Reel: limite"),
    (lambda b: b.por_canal.update(fb=TimeoutError()), 3, "Facebook: a resposta não chegou"),
    (lambda b: b.por_canal.update(fb={"post": {}, "message": "vazio"}), 3, "Facebook: o Buffer recusou"),
    (lambda b: b.por_canal.update(fb={"post": {"id": "p"}}), 3, "Facebook: resposta inesperada"),
    (lambda b: b.canais[1].update(isLocked=True), 2, "Facebook: desconectado"),
    (lambda b: b.canais[1].update(type="group"), 2, "Facebook: o Buffer não posta sozinho"),
    (lambda b: b.canais.append(canal("fb2", "facebook", "page")), 2, "Facebook: achei 2 contas"),
])
def test_uma_rede_que_falha_nao_para_as_outras(reel, capfd, monkeypatch, change, posts, said):
    reel.canais += [canal("fb", "facebook", "page"), canal("tt", "tiktok", "account")]
    change(reel)
    assert enviar(reel, capfd, monkeypatch) == 1 and len(reel.posts) == posts
    assert "10:15: Instagram, TikTok. REEL NÃO CONFIRMADO: " + said in reel.cloud.motivo()


def _canal(**values):
    return lambda b: b.canais[0].update(values)


@pytest.mark.parametrize("change, posts, said", [
    (lambda b: b.cloud.recebido.update(status={"privacyStatus": "public"}), 0, "não ficou certo no YouTube"),
    (lambda b: b.canais.clear(), 0, "não achei Instagram"), (lambda b: b.canais.append(dict(b.canais[0], id="outro")), 0, "achei 2"),
    (_canal(isDisconnected=True), 0, "desconectado"), (_canal(type="profile"), 0, "tipo de conta"),
    (lambda b: setattr(b, "envio", 403), 0, "erro 403"),
    (lambda b: setattr(b, "resposta", {"message": "limite"}), 1, "recusou o Reel: limite"),
    (lambda b: setattr(b, "resposta", TimeoutError()), 1, "confira no Buffer"),
    (lambda b: setattr(b, "resposta", {"post": {"id": "p", "status": "sending", "dueAt": "2099-01-06T13:15:00.000Z"}}), 1, "diferente do pedido"),
])
def test_reel_que_falha_nao_reenvia_o_video(reel, capfd, monkeypatch, change, posts, said):
    change(reel)
    assert enviar(reel, capfd, monkeypatch) == 1
    assert len(reel.cloud.videos) == 1 and len(reel.posts) == posts and said in reel.cloud.motivo()


def test_reel_trocado_depois_da_conferencia_para_tudo(reel, capfd, monkeypatch):
    (reel.cloud.pasta / "reel.txt").write_text("outro texto", encoding="utf-8")
    git(reel.cloud.avp, "commit", "-qam", "troca")
    assert enviar(reel, capfd, monkeypatch) == 1 and not reel.cloud.videos and not reel.posts


def test_reel_pela_metade_ou_vazio(tmp_path):
    assert divulgar.ler(tmp_path) is None
    (tmp_path / "reel.mp4").write_bytes(b"x")
    with pytest.raises(envio.Parou, match="dois arquivos"):
        divulgar.ler(tmp_path)
    for bad in ("  ", "a" * 2201):
        (tmp_path / "reel.txt").write_text(bad, encoding="utf-8")
        with pytest.raises(envio.Parou, match="de 1 a 2200"):
            divulgar.ler(tmp_path)


def test_nunca_na_hora():
    with pytest.raises(envio.Parou, match="Nada sai na hora"):
        divulgar.agendar(None, None, "", (None, ""), AGORA.isoformat(), "", "", AGORA)
    source = open(divulgar.__file__, encoding="utf-8").read()
    assert not [w for w in ("shareNow", "shareNext", "deletePost", "editPost") if w in source]
    assert divulgar.quando("2099-01-06T13:00:00Z") == datetime(2099, 1, 6, 13, 15, tzinfo=timezone.utc)
