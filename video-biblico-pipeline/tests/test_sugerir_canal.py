import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("sugerir_canal", ROOT / "scripts" / "sugerir_canal.py")
canal = importlib.util.module_from_spec(spec)
spec.loader.exec_module(canal)
KEY, NOW = "chave-de-teste-nao-real", datetime(2027, 1, 4, 12, tzinfo=timezone.utc)


def fake(falha=None):
    def get(url, key):
        q, kind = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}, urlsplit(url).path.rsplit("/", 1)[1]
        if kind == "search":
            assert q["publishedAfter"].endswith("T00:00:00Z")
            if falha and q["relevanceLanguage"] == "en":
                raise canal.yt.Stop(falha)
            return json.dumps({"items": [{"id": {"videoId": v}} for v in ("pequeno", "grande1", "poucos1")]}).encode()
        if kind == "videos":
            return json.dumps({"items": [{"id": i, "snippet": {"title": "Mitologia", "channelId": "G" if i == "grande1" else "P", "channelTitle": "C", "publishedAt": "2026-06-01T00:00:00Z"},
                                          "statistics": {"viewCount": "99999" if i == "poucos1" else "700000"}} for i in q["id"].split(",")]}).encode()
        return json.dumps({"items": [{"id": "G", "snippet": {}, "statistics": {"subscriberCount": "4000000"}}, {"id": "P", "snippet": {}, "statistics": {"subscriberCount": "900"}}]}).encode()
    return get


def test_mostra_so_video_visto_em_canal_pequeno_e_do_assunto():
    data = canal.run(NOW, canal.yt.Api(KEY, 36, 80, fake()), 0)
    assert {b["tema"] for b in data["prova"]["buscas"] if b["mostrar"]} == {"Mitologia em desenho"}
    assert set(data["prova"]["videos"]) == {"pequeno"}
    text = canal.page(data)
    assert "700.000 | 900" in text and "Apagar até 2027-01-29" in text and "Ideia do Founder" in text


def test_cota_acabou_avisa_e_guarda_o_que_leu():
    data = canal.run(NOW, canal.yt.Api(KEY, 36, 80, fake("cota")), 0)
    assert len(data["prova"]["buscas"]) == len(data["temas"]) and "parou antes do fim" in canal.page(data)


def test_pasta_no_git_ou_sem_chave_recusa(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("YOUTUBE_API_KEY", KEY)
    assert canal.main(["--saida", str(ROOT / "x"), "--confirm-network"], fake()) == 2
    assert canal.main(["--saida", str(tmp_path / "a"), "--confirm-network"], fake()) == 0
    assert "700" not in capsys.readouterr().out        # log público: só contagem
    monkeypatch.delenv("YOUTUBE_API_KEY")
    assert canal.main(["--saida", str(tmp_path / "b"), "--confirm-network"], fake()) == 2
