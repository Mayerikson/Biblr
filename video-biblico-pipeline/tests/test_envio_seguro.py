"""Travas do envio ao YouTube (MVP15, tarefa 1). O Google é de mentira: nada usa rede nem conta."""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from test_live_gates import live_reason, ready
from vbp import publish
from vbp.obs import StageResult

UPLOAD = "https://www.googleapis.com/auth/youtube.upload"


class Google:
    """Anota o que o código pediria ao Google."""

    def __init__(self, monkeypatch, fail=False):
        self.calls, self.scopes, self.fail = [], [], fail
        creds = SimpleNamespace(to_json=lambda: json.dumps({"scopes": self.scopes[-1]}))

        def ask(_, scopes):
            self.scopes.append(scopes)
            return creds

        flow = lambda path, scopes: SimpleNamespace(run_local_server=lambda port: ask(path, scopes))  # noqa: E731
        for name, values in {
            "google": {}, "google.oauth2": {}, "google_auth_oauthlib": {}, "googleapiclient": {},
            "google.oauth2.credentials": {"Credentials": SimpleNamespace(from_authorized_user_file=ask)},
            "google_auth_oauthlib.flow": {"InstalledAppFlow": SimpleNamespace(from_client_secrets_file=flow)},
            "googleapiclient.discovery": {"build": lambda *a, **k: self},
            "googleapiclient.http": {"MediaFileUpload": lambda path, **k: Path(path).name},
        }.items():
            monkeypatch.setitem(sys.modules, name, SimpleNamespace(**values))

    def videos(self):
        def insert(part, body, media_body):
            self.calls.append(("video", body["status"]["privacyStatus"]))
            if self.fail:
                raise ConnectionError("caiu no meio")
            return SimpleNamespace(next_chunk=lambda: (None, {"id": "INVENTADO01"}))
        return SimpleNamespace(insert=insert)

    def thumbnails(self):
        return SimpleNamespace(set=lambda **k: SimpleNamespace(execute=lambda: self.calls.append(("capa", k["media_body"]))))

    def captions(self):
        raise AssertionError("a legenda não pode ser enviada")


@pytest.fixture
def episode_ready(tmp_path, cfg, monkeypatch):
    ready(tmp_path, cfg)
    (tmp_path / "thumbnail.png").write_bytes(b"capa")
    (tmp_path / "legendas.srt").write_text("1\n", encoding="utf-8")
    Path(cfg["publicacao"]["client_secret"]).write_text("{}", encoding="utf-8")
    monkeypatch.setenv(publish.INTERRUPTOR, "LIGADO")
    return tmp_path


def test_pede_so_a_permissao_de_enviar_e_nao_manda_legenda(episode_ready, cfg, monkeypatch):
    google = Google(monkeypatch)
    plan = publish.publish(episode_ready, cfg, live=True)
    assert google.scopes == [[UPLOAD]] and google.calls == [("video", "private"), ("capa", "thumbnail.png")]
    assert plan["video_id"] == "INVENTADO01" and plan["avisos"] == [publish.LEGENDA_MANUAL]


def test_permissao_larga_so_existe_para_a_legenda():
    """Founder, 01/01/2027: a legenda sobe sozinha. A permissão mora num arquivo só, e ele não sabe editar nem apagar."""
    root = Path(publish.__file__).parents[1]
    wide = re.compile(r"auth/youtube(\.force-ssl|partner)?[\"'\s]|\.captions\(\)")
    assert [p.name for d in ("vbp", "scripts") for p in (root / d).rglob("*.py") if wide.search(p.read_text(encoding="utf-8"))] == ["envio.py"]
    code = (root / "vbp" / "envio.py").read_text(encoding="utf-8")
    assert "DELETE" not in code and set(re.findall(r"youtube/v3/([\w/]+)", code)) == {"videos", "thumbnails/set", "captions"}
    assert set(re.findall(r'pedir\("(\w+)"', code)) == {"POST", "PUT"}


@pytest.mark.parametrize("value", [None, "", "DESLIGADO", "ligado", "1", "true", "sim"])
def test_interruptor_comeca_desligado(episode_ready, cfg, monkeypatch, value):
    google = Google(monkeypatch)
    monkeypatch.delenv(publish.INTERRUPTOR)
    if value is not None:
        monkeypatch.setenv(publish.INTERRUPTOR, value)
    assert "DESLIGADO" in live_reason(episode_ready, cfg)
    assert google.calls == google.scopes == [] and not (cfg.workspace / "envios").exists()


def test_so_um_envio_por_dia(episode_ready, cfg, monkeypatch):
    google = Google(monkeypatch)
    publish.publish(episode_ready, cfg, live=True)
    sent = list(google.calls)
    assert "um envio por dia" in live_reason(episode_ready, cfg) and google.calls == sent
    day = next((cfg.workspace / "envios").iterdir())
    day.rename(day.with_name("2020-01-01.json"))   # no dia seguinte, volta a poder
    publish.publish(episode_ready, cfg, live=True)
    assert len(google.calls) == 2 * len(sent)


def test_tentativa_que_falha_tambem_conta(episode_ready, cfg, monkeypatch):
    google = Google(monkeypatch, fail=True)
    with pytest.raises(ConnectionError):
        publish.publish(episode_ready, cfg, live=True)
    assert "confira no YouTube Studio" in live_reason(episode_ready, cfg) and len(google.calls) == 1


def test_dois_envios_ao_mesmo_tempo_so_um_passa(tmp_path):
    (tmp_path / "v.mp4").write_bytes(b"v")
    publish.reservar_dia(tmp_path / "envios" / "dia.json", tmp_path / "v.mp4")
    with pytest.raises(StageResult, match="um envio por dia"):
        publish.reservar_dia(tmp_path / "envios" / "dia.json", tmp_path / "v.mp4")


def test_sem_conseguir_registrar_nao_envia(episode_ready, cfg, monkeypatch):
    google = Google(monkeypatch)
    cfg.workspace.mkdir(parents=True, exist_ok=True)
    (cfg.workspace / "envios").write_text("não é pasta", encoding="utf-8")
    assert "nada foi enviado" in live_reason(episode_ready, cfg) and google.calls == []


def test_o_dia_vira_a_meia_noite_de_brasilia(cfg):
    assert publish._reserva(cfg, datetime(2027, 1, 5, 2, 59, tzinfo=timezone.utc)).stem == "2027-01-04"
    assert publish._reserva(cfg, datetime(2027, 1, 5, 3, 0, tzinfo=timezone.utc)).stem == "2027-01-05"


@pytest.mark.parametrize("content, ok", [
    ({"scopes": [UPLOAD]}, True), ({"scopes": [UPLOAD, "https://www.googleapis.com/auth/youtube.force-ssl"]}, False), ({}, False)])
def test_permissao_antiga_guardada_nao_e_usada(episode_ready, cfg, monkeypatch, content, ok):
    google = Google(monkeypatch)
    Path(cfg["publicacao"]["token_path"]).write_text(json.dumps(content), encoding="utf-8")
    if ok:
        assert publish.publish(episode_ready, cfg, live=True)["video_id"]
    else:
        assert "autorize de novo" in live_reason(episode_ready, cfg) and google.calls == []


def test_saida_do_programa_avisa_da_legenda(make_pipeline, episode):
    from vbp import approval
    p = make_pipeline()
    p.state.add_episode(*episode)
    p.run("EP001")
    approval.approve(p.state, "EP001", p.ep_dir("EP001"), "Revisor")
    last = p.run("EP001")["stages"][-1]
    assert (p.ep_dir("EP001") / "legendas.srt").exists() and last["stage"] == "PUBLICACAO" and publish.LEGENDA_MANUAL in last["reason"]
