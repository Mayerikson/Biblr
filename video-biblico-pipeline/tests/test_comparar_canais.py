import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("comparar_canais", ROOT / "scripts" / "comparar_canais.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)
KEY = "chave-de-teste-nao-real"
NOW = datetime(2027, 1, 1, tzinfo=timezone.utc)
CFG = {"regras": {"videos_por_canal": 60, "idade_minima_dias": 28, "idade_maxima_dias": 730, "mostrar": 2, "dias_de_guarda": 25},
       "canais": [{"endereco": "@a", "motivo": "x"}, {"endereco": "@some", "motivo": "y"}]}


def fake(url, key):
    assert key == KEY and KEY not in url
    q = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
    kind = urlsplit(url).path.rsplit("/", 1)[1]
    if kind == "channels":
        rows = [] if q["forHandle"] == "@some" else [{"id": "UCa", "snippet": {"title": "Canal A"}, "statistics": {"subscriberCount": "9"},
                                                      "contentDetails": {"relatedPlaylists": {"uploads": "UUa"}}}]
        return json.dumps({"items": rows}).encode()
    if kind == "playlistItems":
        start = 50 if q.get("pageToken") else 0
        body = {"items": [{"contentDetails": {"videoId": f"v{n:03}"}} for n in range(start, start + 50)]}
        return json.dumps(body if start else {**body, "nextPageToken": "p2"}).encode()
    day = {"v000": "2026-12-30", "v001": "2023-01-01"}      # novo demais e velho demais
    rows = [{"id": i, "snippet": {"title": "Por que | <b>?", "publishedAt": day.get(i, "2026-06-01") + "T00:00:00Z"}, "contentDetails": {"duration": "PT1M5S"},
             "statistics": {} if i == "v002" else {"viewCount": str(int(i[1:]) * 10)}} for i in q["id"].split(",")]
    return json.dumps({"items": rows}).encode()


def test_compara_dentro_do_canal_e_avisa_o_que_faltou():
    data = cc.collect(CFG, cc.Api(KEY, 0, 100, fake), NOW)
    a, some = data["canais"]
    assert a["lidos"] == 60 and len(a["videos"]) == 57      # sem o novo, o velho e o que não mostra visualizações
    assert [v["id"] for v in a["videos"][:2]] == ["v059", "v058"] and a["videos"][0]["segundos"] == 65
    assert some["aviso"] == "canal não encontrado"
    text = cc.page(data)
    assert "1:05" in text and "**canal não encontrado**" in text and "<b>" not in text and "Apagar até 2027-01-26" in text


def test_quando_publica_usa_brasilia_e_separa_a_duracao():
    def v(n, secs, when):
        return {"segundos": secs, "publicado_em": when, "visualizacoes": 100 - n}
    rows = [v(n, 60, "2026-06-07T12:00:00Z" if n < 4 else "2026-06-10T01:00:00Z") for n in range(16)] + [v(50, 300, "2026-06-05T21:00:00Z")]
    short, long = cc.quando(rows)[2:4]
    assert short == "| até 3 min | 16 | terça (12), domingo (4) | 22h (12), 9h (4) | domingo 9h (4) |"      # 1h UTC de quarta é terça, 22h
    assert long == "| 3 a 8 min | 1 | sexta (1) | 18h (1) | poucos vídeos |"
    assert cc.quando([v(0, None, "2026-06-05T21:00:00Z")]) == []


def test_avisa_quando_o_estudo_muda():
    rows = [{"segundos": 60, "publicado_em": "2026-06-07T13:00:00Z"}] * 12      # 10h em Brasília
    table = cc.config()["horarios"]
    assert "continua valendo" in cc.conferir_regra([{"videos": rows}], table)[0]
    late = [r | {"publicado_em": "2026-06-07T21:00:00Z"} for r in rows]
    lines = cc.conferir_regra([{"videos": late}], table)
    assert "REVER" in lines[0] and "sem vídeos suficientes" in lines[1]


def test_erro_da_api_fica_escrito_e_nao_vira_zero():
    def recusa(url, key):
        raise cc.yt.Stop("HTTP 403: quotaExceeded")
    data = cc.collect(CFG, cc.Api(KEY, 0, 100, recusa), NOW)
    assert all("quotaExceeded" in c["aviso"] for c in data["canais"])


def test_teto_de_pedidos():
    data = cc.collect(CFG, cc.Api(KEY, 0, 2, fake), NOW)
    assert "teto de unidades" in data["erro"]


@pytest.mark.parametrize("text,total", [("PT11M", 660), ("PT1H2M3S", 3723), ("P1DT1S", 86401), ("P0D", 0), ("", None), ("x", None)])
def test_duracao(text, total):
    assert cc.seconds(text) == total


def test_nao_grava_dentro_do_git_nem_sem_confirmar(tmp_path, monkeypatch):
    monkeypatch.setenv("YOUTUBE_API_KEY", KEY)
    assert cc.main(["--saida", str(tmp_path / "x")], fake) == 2
    assert cc.main(["--saida", str(ROOT / "saida-proibida"), "--confirm-network"], fake) == 2
