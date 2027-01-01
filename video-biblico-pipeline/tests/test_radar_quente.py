import importlib.util
import json
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
from xml.sax.saxutils import escape

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("radar_quente", ROOT / "scripts" / "radar_quente.py")
quente = importlib.util.module_from_spec(spec)
spec.loader.exec_module(quente)
NOW = datetime(2027, 1, 1, 15, tzinfo=timezone.utc)
POLVO, ESPORTE = "turma-do-polvo", "teste-esporte-famosos"
PAGES = {"Eclipse solar": ("fenômeno astronômico", 1), "Superlua": ("Lua cheia perto da Terra", 4), "Marte": ("planeta do sistema solar", 4), "Vulcão": ("estrutura geológica", 4), "Coisa": ("", 1), "Globo": ("emissora brasileira", 1)}


class Web:
    """Respostas sintéticas da Wikimedia. O segundo valor de PAGES é quantas vezes a visita cresceu."""

    def __init__(self, down=()):
        self.down = down

    def fetch(self, url):
        part, q = urlsplit(url), {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        if part.hostname in self.down:
            raise quente.market.ResearchDiscoveryError("HTTP 403 Forbidden")
        if "/top-per-country/" in url:
            bits = part.path.split("/")
            new = int(bits[-1]) == 30
            rows = [("Superlua", 9000 if new else 2000), ("Vulcão", 8000 if new else 2000), ("Eclipse solar", 3000)] if bits[-5] == "BR" else []
            body = {"items": [{"country": bits[-5], "access": "all-access", "year": bits[-3], "month": bits[-2], "day": bits[-1],
                               "articles": [{"article": t, "project": "pt.wikipedia", "rank": n, "views_ceil": v} for n, (t, v) in enumerate(rows, 1)]}]}
        elif "/per-article/" in url:
            bits = part.path.split("/")
            start = datetime.strptime(bits[-2], "%Y%m%d")
            grow = PAGES.get(unquote(bits[-4]).replace("_", " "), ("", 1))[1]
            body = {"items": [{"timestamp": f"{start + timedelta(days=i):%Y%m%d}00", "views": 100 * (grow if i >= 9 else 1)} for i in range(12)]}
        elif q.get("list") == "search":
            body = {"query": {"search": [{"title": t} for t in ("Final de 1977", "Eclipse solar")]}}
        else:
            names = q["titles"].split("|")
            body = {"query": {"pages": [{"title": n, "description": PAGES[n][0], "categories": []} if n in PAGES else {"title": n, "missing": True} for n in names]}}
        return quente.market.FetchResult(url, "application/json", json.dumps(body).encode())


def feed(*rows, hours=2):
    """rows: (busca, manchete, volume)"""
    items = "".join(f"<item><title>{escape(t)}</title><approx_traffic>{v}</approx_traffic><pubDate>{format_datetime(NOW - timedelta(hours=hours))}</pubDate><news_item><news_item_title>{escape(h)}</news_item_title>"
                    f"<news_item_url>https://jornal.example/a_(b)</news_item_url><news_item_source>Jornal</news_item_source></news_item></item>" for t, h, v in rows)
    return f"<rss><channel>{items}</channel></rss>".encode()


def go(tmp_path, canal, theme=None, rows=(("lotofacil", "Resultado da loteria", "200+"),), down=(), hours=2, **ficha_extra):
    regras, ficha = quente.load(canal)
    ficha |= ficha_extra
    raw = {}

    def rss(geo):
        if "trends" in down:
            raise quente.market.ResearchDiscoveryError("HTTP 403 Forbidden")
        raw[geo] = feed(*(rows if geo == "BR" else (("lotofacil", "Resultado da loteria", "200+"),)), hours=hours)
        return raw[geo]
    source = quente.market.Recorder(250, fetcher=Web(down), rss=rss, sleep=lambda s: None)
    data = quente.run(regras, ficha, tmp_path / f"s{len(list(tmp_path.iterdir()))}", NOW, theme, source, raw)
    return data, quente.page_md(regras, data)


def test_so_a_turma_do_polvo_esta_ligada(tmp_path):      # ligada pelo Founder em 01/01/2027
    for file in (ROOT / "config" / "quente").glob("*.toml"):
        assert quente.load(file.stem)[1]["quente"] is (file.stem == POLVO)
    assert quente.main(["--canal", ESPORTE, "--saida", str(tmp_path / "a"), "--confirm-network"]) == 2
    assert not (tmp_path / "a").exists()
    for name in ("../radar2", "nao-existe"):
        with pytest.raises(ValueError):
            quente.load(name)


def test_eclipse_serve_ao_polvo_e_nao_ao_esporte(tmp_path):
    polvo = go(tmp_path, POLVO, "eclipse do Sol")[0]["temas"][0]
    assert (polvo["resposta"], polvo["prazo"], polvo["artigo"]) == ("faça", "qualquer época", "Eclipse solar")
    assert polvo["partes"]["subindo"]["nota"] == 50
    outro = go(tmp_path, ESPORTE, "eclipse do Sol")[0]["temas"][0]
    assert outro["resposta"] == "não faça" and outro["nota"] <= 30 and "não é assunto" in outro["motivo"]


def test_final_de_campeonato_espera_ate_estar_em_alta(tmp_path):
    assert go(tmp_path, POLVO, "final de campeonato")[0]["temas"][0]["resposta"] == "não faça"
    data, text = go(tmp_path, ESPORTE, "final de campeonato")
    row = data["temas"][0]
    assert row["resposta"] == "espere" and row["artigo"] is None   # "Final de 1977" não é o tema
    assert row["partes"]["subindo"]["nota"] is None and "| não sei |" in text and "só 2 das 4 partes" in text and "estimativa" in text
    row = go(tmp_path, ESPORTE, "final de campeonato", rows=(("final do campeonato", "Jogadores prontos", "2000+"),))[0]["temas"][0]
    assert (row["resposta"], row["prazo"]) == ("faça", "hoje")


def test_sem_dado_e_nao_sei_e_nunca_zero(tmp_path):
    data, text = go(tmp_path, POLVO, "blorfe zunico", down=("pt.wikipedia.org", "trends"))
    row = data["temas"][0]
    assert row["nota"] is None and row["resposta"] == "espere" and row["prazo"] == "não sei"
    assert all(p["nota"] is None for p in row["partes"].values()) and "Nota não sei" in text and "ATENÇÃO: Google Trends caiu" in text


def test_seguranca_vale_mais_que_a_conta(tmp_path):
    row = go(tmp_path, POLVO, "superlua", rows=(("superlua", "Homem mata vizinho e é preso durante a superlua", "20000+"),))[0]["temas"][0]
    assert row["resposta"] == "não faça" and row["partes"]["seguro"]["nota"] == 0
    row = go(tmp_path, ESPORTE, "fulano", rows=(("fulano", "Morre o ator Fulano, famoso cantor", "20000+"),))[0]["temas"][0]
    assert row["resposta"] == "espere" and "delicado" in row["motivo"]


def test_tema_ja_feito_e_falta_de_tempo(tmp_path):
    assert "já foi feito" in go(tmp_path, POLVO, "polvo")[0]["temas"][0]["motivo"]
    rows = (("final do campeonato", "Jogadores prontos", "2000+"),)
    row = go(tmp_path, ESPORTE, "final de campeonato", rows=rows, horas_para_publicar=23)[0]["temas"][0]
    assert row["resposta"] == "não faça" and row["motivo"].startswith("não dá tempo")


def test_sugerir_traz_ate_cinco_com_prova_link_e_prazo(tmp_path):
    jogos = tuple((f"time{n} vs rival{n}", "Jogadores e escalação da liga", "200+") for n in range(8))
    data, text = go(tmp_path, ESPORTE, rows=jogos)
    assert len(data["temas"]) == 5 and all(t["resposta"] == "faça" and t["prova"] and t["prazo"] == "hoje" for t in data["temas"])
    assert "https://jornal.example/a_%28b%29" in text and "Jogadores e escalação" not in text   # manchete de terceiro não sai na página
    polvo = go(tmp_path, POLVO, rows=jogos)[0]["temas"]
    assert {t["tema"] for t in polvo} == {"Superlua", "Vulcão"} and {t["prazo"] for t in polvo} == {"esta semana"}


def test_palavra_com_dois_sentidos_nao_vira_sugestao(tmp_path):
    rows = (("marte", "MLB: Ketel Marte trade, baseball players", "20000+"),)
    data, _ = go(tmp_path, POLVO, rows=rows, down=("wikimedia.org",))
    assert data["temas"] == []
    row = go(tmp_path, POLVO, "marte", rows=rows)[0]["temas"][0]
    assert row["resposta"] == "espere" and row["partes"]["combina"]["nota"] is None


def test_manchete_sozinha_nao_basta(tmp_path):
    """Os dois erros do primeiro ensaio de verdade, 01/01/2027."""
    rows = (("globo", "Inter contrata zagueiro campeão da Copa", "10000+"), ("millie family photo", "Shares photo with kids for the holidays", "2000+"))
    for canal in (POLVO, ESPORTE):
        assert not {"globo", "millie family photo"} & {t["tema"] for t in go(tmp_path, canal, rows=rows)[0]["temas"]}
    data, text = go(tmp_path, ESPORTE, "globo", rows=rows)
    assert data["temas"][0]["resposta"] == "espere" and "só as manchetes" in text


def test_categoria_solta_nao_define_o_assunto():
    """Erro do segundo ensaio: "supermarket" virou tecnologia."""
    regras, _ = quente.load(POLVO)
    page = {"artigo": "Supermarket", "descricao": "self-service shop", "categorias": ["Technology in society", "Retail formats"]}
    assert quente.page_area(regras, page) is None
    assert quente.page_area(regras, page | {"categorias": ["Futebolistas de Portugal", "Treinadores do FC Porto"]}) == "esporte"
    assert quente.page_area(regras, None) is None


def test_dia_sem_tema_diz_que_nao_tem_e_queda_diz_que_nao_sabe(tmp_path):
    assert "**Hoje não tem.**" in go(tmp_path, ESPORTE)[1]
    assert "Não sei se hoje tem" in go(tmp_path, ESPORTE, down=("trends",))[1]


def test_fluxo_so_no_botao_e_so_leitura():
    flow = (ROOT.parent / ".github" / "workflows" / "quente.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch:" in flow and "contents: read" in flow and "type: boolean, default: false" in flow
    for word in ("schedule:", "push:", "pull_request", ": write", "secrets."):
        assert word not in flow
