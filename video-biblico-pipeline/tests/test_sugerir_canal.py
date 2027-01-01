import importlib.util
import json
from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, unquote, urlsplit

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


class Wiki:
    """Mitologia dobra de um ano para o outro; o resto fica igual. Alemão não tem artigo; um artigo só tem 3 meses."""
    def __init__(self, cai=""):
        self.cai = cai

    def fetch(self, url):
        q, at = parse_qs(urlsplit(url).query), urlsplit(url).path
        if self.cai and self.cai in url:
            raise OSError("fora do ar")
        if "titles" in q:
            pages = [{"title": t, **({} if q["lllang"] == ["de"] else {"langlinks": [{"title": t}]})} for t in q["titles"][0].split("|")]
            return SimpleNamespace(data=json.dumps({"query": {"pages": pages}}).encode())
        name = unquote(at.split("/")[9])
        up = "mythology" in name
        return SimpleNamespace(data=json.dumps({"items": [{"views": 200 if up and n >= 108 else 100} for n in range(3 if name == "Hades" else 120)]}).encode())


def rss(land):
    if land != "BR":
        raise OSError("fora do ar")
    return "<rss><item><title>flamengo</title><n>Futebol hoje</n></item></rss>".encode()


def test_meses_fechados():
    assert canal.months(date(2027, 1, 1), 10) == ("2017010100", "2026123100") and canal.months(date(2027, 3, 9), 10) == ("2017030100", "2027022800")


def test_separa_constante_sazonal_pico_e_mudanca():
    flat = [100] * 120
    natal = [300 if n % 12 == 11 else 100 for n in range(120)]
    copa = [900 if n in (17, 18, 70, 71, 113, 114) else 100 for n in range(120)]
    pandemia = [5000 if n in (38, 39) else 100 for n in range(120)]
    caiu = [100] * 108 + [50] * 12
    got = {k: canal.shape(v, 0) for k, v in {"flat": flat, "natal": natal, "copa": copa, "pandemia": pandemia, "caiu": caiu}.items()}
    assert {k: v["tipo"] for k, v in got.items()} == {"flat": "constante", "natal": "sazonal", "copa": "vive de picos", "pandemia": "constante", "caiu": "mudando"}
    assert got["natal"]["meses"] == ["dez"] and got["pandemia"]["picos"] == [38, 39] and got["pandemia"]["normal"] == 100 and got["copa"]["constancia"] < got["flat"]["constancia"]
    assert canal.shape(natal, 2)["meses"] == ["fev"]           # a janela pode começar em março


def test_cada_mercado_usa_o_seu_pais_e_falta_nao_vira_zero():
    data = canal.run(NOW, canal.yt.Api(KEY, 36, 80, fake()), 0, Wiki(), rss)
    br, us, _ = [{r["tema"]: r for r in m["conta"]} for m in data["mercados"]]
    assert br["Mitologia em desenho"]["forma"]["tendencia"] == 100 and br["Mitologia em desenho"]["sinais"]["tendencia"] == 100 and data["falhas"] == 0
    assert br["Futebol em desenho"]["sinais"]["em_alta"] == 100 and all("em_alta" not in r["sinais"] and r["conhecido"] == 90 for r in us.values())
    assert "não respondeu" in canal.page(data)


def test_wikipedia_fora_do_ar_fica_sem_dado():
    data = canal.run(NOW, canal.yt.Api(KEY, 36, 80, fake()), 0, Wiki(cai="wikimedia.org"), rss)
    assert all(r["conhecido"] == 10 and r["forma"] is None for r in data["mercados"][0]["conta"]) and "sem dado" in canal.page(data)


def test_mostra_so_video_visto_em_canal_pequeno_e_do_assunto():
    data = canal.run(NOW, canal.yt.Api(KEY, 36, 80, fake()), 0, Wiki(), rss)
    assert {b["tema"] for b in data["prova"]["buscas"] if b["mostrar"]} == {"Mitologia em desenho"}
    assert set(data["prova"]["videos"]) == {"pequeno"}
    text = canal.page(data)
    assert "700.000 | 900" in text and "Apagar até 2027-01-29" in text and "Ideia do Founder" in text


def test_cota_acabou_avisa_e_guarda_o_que_leu():
    data = canal.run(NOW, canal.yt.Api(KEY, 36, 80, fake("cota")), 0, Wiki(), rss)
    assert len(data["prova"]["buscas"]) == len(data["temas"]) and "parou antes do fim" in canal.page(data)


def test_pasta_no_git_ou_sem_chave_recusa(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("YOUTUBE_API_KEY", KEY)
    assert canal.main(["--saida", str(ROOT / "x"), "--confirm-network"], fake(), Wiki(), rss) == 2
    assert canal.main(["--saida", str(tmp_path / "a"), "--confirm-network"], fake(), Wiki(), rss) == 0
    assert "700" not in capsys.readouterr().out        # log público: só contagem
    monkeypatch.delenv("YOUTUBE_API_KEY")
    assert canal.main(["--saida", str(tmp_path / "b"), "--confirm-network"], fake(), Wiki(), rss) == 2
