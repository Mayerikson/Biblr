import importlib.util
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("radar", ROOT / "scripts" / "radar.py")
radar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(radar)
NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
KEY = "chave-de-teste-nao-real"


class Wiki:
    """Respostas sintéticas no formato da Wikimedia. A formiga é forte lá e fraca aqui; o leão, o contrário."""

    def __init__(self, down=()):
        self.down, self.cfg = down, radar.config()
        self.order = [t["artigos"][0] for t in self.cfg["lista"]]

    def views(self, project, title):
        place, last = self.order.index(title.split(":")[-1]), len(self.order)
        if title.endswith("Formiga"):
            return 50 if project == "pt" else 9000
        if title.endswith("Morcego"):   # forte só no grupo de aposta
            return 8000 if project in ("ko", "ja", "tr", "id") else 60
        if title.endswith("Leão"):
            return 9000 if project == "pt" else 50
        return 1000 + 10 * (last - place)

    def __call__(self, url):
        part, query = urlsplit(url), {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        if any(d in url for d in self.down):
            raise radar.market.ResearchDiscoveryError("HTTP 503")
        if "/aggregate/" in url or "/per-article/" in url:
            bits = part.path.split("/")
            start, end = (datetime.strptime(b[:8], "%Y%m%d").date() for b in bits[-2:])
            value = 10_000_000 if "/aggregate/" in url else self.views(bits[bits.index("per-article") + 1][:2], unquote(bits[-4]))
            return {"items": [{"timestamp": f"{start + timedelta(days=i):%Y%m%d}00", "views": value} for i in range((end - start).days + 1)]}
        names = query["titles"].split("|")
        if query["prop"] == "langlinks":
            return {"query": {"pages": [{"title": n, "langlinks": [{"title": f"{query['lllang']}:{n}"}]} for n in names]}}
        if query["prop"] == "info":
            return {"query": {"pages": [{"title": n, "varianttitles": {"zh-tw": "TW" + n}} for n in names]}}
        return {"query": {"pages": [{"title": n, "pageprops": {"disambiguation": ""}} if n == "es:Elefante" else {"title": n} for n in names]}}


def source(down=(), trends=None):
    wiki = Wiki(down)

    class Fetch:
        def fetch(self, url):
            return radar.market.FetchResult(url, "application/json", json.dumps(wiki(url)).encode())

    rss = trends or (lambda geo: f"<rss><channel><item><title>{'en:Formiga gigante' if geo == 'AU' else 'futebol'}</title><approx_traffic>500+</approx_traffic></item></channel></rss>".encode())
    return radar.market.Recorder(radar.MAX_REQUESTS, fetcher=Fetch(), rss=rss, sleep=lambda s: None)


def many(query, kind, limit):
    return [{"id": str(i)} for i in range(40)]


def test_radar_brings_what_is_strong_abroad_and_takes_what_is_strong_here(tmp_path):
    src = source()
    data = radar.run(radar.config(), tmp_path / "r", NOW, src, many)
    first = data["sugestoes"][0]
    assert (first["tema"], first["tipo"], first["la"]["posicao"], first["aqui"]["posicao"]) == ("formiga", "trazer", 1, 30)
    assert [r["tema"] for r in data["sugestoes"] if r["tipo"] == "levar"] == ["leao"]
    bets = [r for r in data["sugestoes"] if r["tipo"] == "aposta"]
    assert [r["tema"] for r in bets] == ["morcego"] and radar.config()["idiomas"][bets[0]["idioma"]]["grupo"] == "aposta"
    assert len({r["tema"] for r in data["sugestoes"]}) == len(data["sugestoes"])
    assert len(src.rows) < radar.MAX_REQUESTS and data["pedidos"]["falhas"] == 0
    page = (tmp_path / "r" / "radar.md").read_text(encoding="utf-8")
    assert "Austrália (“en:Formiga gigante”, 500+)" in page
    assert "falta a chave" in page and not (tmp_path / "r" / "youtube").exists()


def test_themes_already_made_or_without_free_footage_are_never_suggested(tmp_path):
    cfg = radar.config()
    cfg["ja_feitos"] = ["formiga"]
    data = radar.run(cfg, tmp_path / "a", NOW, source(), lambda q, k, n: [] if q == "lion" else many(q, k, n))
    assert not {"formiga", "leao"} & {r["tema"] for r in data["sugestoes"]}
    assert data["filmagens"]["leao"] == 0


def test_silent_archive_is_not_counted_as_zero_footage(tmp_path):
    def busy(*args):
        raise RuntimeError("ocupado")
    data = radar.run(radar.config(), tmp_path / "a", NOW, source(), busy)
    assert data["sugestoes"] == [] and all("sem resposta" in str(v) for v in data["filmagens"].values())
    assert "Sem sugestão nesta semana" in (tmp_path / "a" / "radar.md").read_text(encoding="utf-8")


def test_theme_that_is_strong_on_both_sides_is_not_called_weak():
    cfg, line = radar.config(), [t["id"] for t in radar.config()["lista"] if t["id"] != "gato"]
    here = {k: {"por_milhao": 100 - n, "mudanca": 0, "frente_aos_outros": 0} for n, k in enumerate(line)}
    there = {**here, line[3]: here[line[3]] | {"por_milhao": 999}, line[25]: here[line[25]] | {"por_milhao": 998}}
    rows = [r for r in radar.compare(cfg, {"pt": here, "en": there}, {}) if r["tipo"] == "trazer"]
    assert [r["tema"] for r in rows] == [line[25]]
    assert radar.compare(cfg, {"pt": here, "en": dict(list(there.items())[:11])}, {}) == []


def test_ambiguous_article_is_dropped_instead_of_looking_unpopular(tmp_path):
    data = radar.run(radar.config(), tmp_path / "a", NOW, source(), many)
    assert "es" not in data["nomes"]["elefante"] and "en" in data["nomes"]["elefante"]


def test_general_fall_is_not_a_risk_but_falling_more_than_the_others_is():
    cfg, view = radar.config(), {"posicao": 1, "por_milhao": 1, "mudanca": -30}
    row = {"tipo": "trazer", "aqui": view, "la": view | {"frente_aos_outros": -2}}
    assert radar.risks(cfg, row, 40) == []
    row["la"]["frente_aos_outros"] = -25
    assert "mais do que os outros" in radar.risks(cfg, row, 40)[0]
    assert "outro artigo principal" in " ".join(radar.risks(cfg, row | {"comparados": 20, "aqui": view | {"posicao": 20}}, 40))


def test_missing_sources_are_reported_and_do_not_stop_the_rest(tmp_path):
    def rss(geo):
        if geo == "TW":
            raise ValueError("fora do ar")
        return b"<rss><channel><item><title>futebol</title></item></channel></rss>"
    data = radar.run(radar.config(), tmp_path / "a", NOW, source(down=("zh.wikipedia/",), trends=rss), many)
    page = (tmp_path / "a" / "radar.md").read_text(encoding="utf-8")
    assert data["sugestoes"] and "zh" not in data["temas_comparados"]
    assert "Taiwan:** Google Trends, sem resposta" in page and "chinês:** 0 de 30" in page


def test_youtube_is_separate_raw_and_never_changes_the_choice(tmp_path):
    urls = []

    def get(url, key):
        assert key == KEY and KEY not in url
        urls.append(url)
        query = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        kind = urlsplit(url).path.rsplit("/", 1)[1]
        if kind == "search":
            return json.dumps({"items": [{"id": {"videoId": "video00001"}}]}).encode()
        if kind == "videos":
            return json.dumps({"items": [{"id": "video00001", "snippet": {"title": "<b>x</b>", "channelId": "c", "channelTitle": "C", "publishedAt": "2026-12-01T00:00:00Z"}, "statistics": {"viewCount": "98765"}}]}).encode()
        return json.dumps({"items": [{"id": "c", "snippet": {"title": "C"}, "statistics": {"subscriberCount": "432"}}]}).encode()

    plain = radar.run(radar.config(), tmp_path / "a", NOW, source(), many)
    full = radar.run(radar.config(), tmp_path / "b", NOW, source(), many, KEY, get)
    assert full["sugestoes"] == plain["sugestoes"] and len(urls) == sum('/search?' in u for u in urls) + 2 <= 42
    text = (tmp_path / "b" / "radar.json").read_text(encoding="utf-8") + (tmp_path / "b" / "radar.md").read_text(encoding="utf-8")
    clips = (tmp_path / "b" / "youtube" / "youtube.html").read_text(encoding="utf-8")
    assert "98765" not in text and KEY not in text + clips
    assert "98765" in clips and "432" in clips and "<b>x" not in clips and "Apague até 2027-01-24" in clips
    assert {"BR"} < {parse_qs(urlsplit(u).query)["regionCode"][0] for u in urls if "/search?" in u}


@pytest.mark.parametrize("name,text,found", [("アリ", "アリの巣", True), ("アリ", "アリーナ 公演", False), ("코끼리", "아기코끼리", True), ("Ant", "Giant", False), ("Ants", "ants", True), ("Leão", "leões", False)])
def test_names_match_whole_words_in_each_script(name, text, found):
    assert bool(radar.re.search(radar.word(name), text, radar.re.I)) is found


def test_network_needs_explicit_permission_and_a_new_folder(tmp_path):
    assert radar.main(["--saida", str(tmp_path / "x")]) == 2
    assert radar.main(["--saida", str(tmp_path), "--confirm-network"]) == 2


FIELDS = ["schema", "tema", "idioma", "pais", "publico", "infantil", "motivo", "provas", "filmagens_livres", "risco", "origem", "escolhido_em"]


def saved_owl():
    """Recorte da execução 52872556111: coruja para o português e elefante para o espanhol."""
    view = {"por_dia": 1, "por_milhao": 1, "mudanca": 0, "frente_aos_outros": 0}
    row = lambda tema, tipo, idioma, nome, la, aqui: {"tema": tema, "tipo": tipo, "idioma": idioma, "nome": nome, "comparados": 24, "la": view | {"posicao": la},
                                                      "aqui": view | {"posicao": aqui}, "em_alta": [], "filmagens": 28, "riscos": []}
    return {"versao": 1, "data": "2026-12-31", "nomes": {"coruja": {"pt": {"artigo": "Strigiformes"}, "zh": {"artigo": "貓頭鷹"}}, "elefante": {}},
            "sugestoes": [row("coruja", "trazer", "zh", "por que a coruja gira a cabeça", 6, 20), row("elefante", "levar", "es", "elefante nunca esquece", 26, 5)]}


def test_chosen_suggestion_becomes_the_exact_theme_for_the_engine():
    theme = radar.handoff(radar.config(), NOW, "1", "52872556111", saved_owl(), real=True)
    assert list(theme) == FIELDS
    assert theme["tema"] == "Por que a coruja gira a cabeça?" and (theme["idioma"], theme["pais"]) == ("pt-BR", "BR")
    assert theme["filmagens_livres"] == 28 and theme["infantil"] is None and theme["risco"] is None
    assert theme["provas"][0].startswith("https://zh.wikipedia.org/wiki/%E8%B2%93") and "owl+filetype" in theme["provas"][2]
    assert "52872556111, sugestão 1" in theme["origem"] and theme["escolhido_em"].startswith("2026-12-30T12")
    assert "```text\nPor que a coruja gira a cabeça?\n```" in radar.handoff_page(radar.config(), theme)


@pytest.mark.parametrize("number,typed,reason", [("2", "", "só fala português"), ("3", "", "não existe a de número 3"), ("0", "", "não existe"), ("-1", "", "não existe"),
                                                  ("1", "Outro tema", "só um dos dois"), ("", "", "só um dos dois"), ("", "oi", "de 5 a 200"), ("", "x" * 201, "de 5 a 200")])
def test_choice_that_the_engine_cannot_use_stops_with_a_reason(number, typed, reason):
    with pytest.raises(ValueError, match=reason):
        radar.handoff(radar.config(), NOW, number, "1", saved_owl(), typed)


def test_typed_theme_keeps_the_words_and_leaves_the_unknown_empty(tmp_path):
    assert radar.main(["--saida", str(tmp_path / "t"), "--tema", "  Obsidiana do Minecraft  na vida real "]) == 0
    theme = json.loads((tmp_path / "t" / "tema.json").read_text(encoding="utf-8"))
    assert list(theme) == FIELDS and theme["tema"] == "Obsidiana do Minecraft na vida real" and theme["origem"] == "digitado"
    assert theme["provas"] == [] and all(theme[k] is None for k in ("publico", "infantil", "motivo", "filmagens_livres", "risco", "escolhido_em"))
    page = (tmp_path / "t" / "tema.md").read_text(encoding="utf-8")
    assert "não conferidas" in page and "Ensaio" in page
    assert "já foi feito" in radar.handoff_page(radar.config(), radar.handoff(radar.config(), NOW, typed="Por que o gato sempre cai em pé?"))


def test_every_theme_of_the_list_fits_the_engine_form():
    texts = [radar.phrase(t["nome"]) for t in radar.config()["lista"]]
    assert all(5 <= len(t) <= 200 and t[0].isupper() for t in texts) and "Elefante nunca esquece" in texts


def test_radar_page_tells_how_to_choose(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_RUN_ID", "777")
    data = radar.run(radar.config(), tmp_path / "r", NOW, source(), many)
    assert "Em **execucao**, `777`" in (tmp_path / "r" / "radar.md").read_text(encoding="utf-8")
    assert radar.handoff(radar.config(), NOW, "1", "777", data)["tema"] == "Por que a formiga é tão forte?"
