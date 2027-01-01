"""Folha de quadros: busca completa, licença, original de 1280x720 e aviso do que faltou. Sem rede."""
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("folha", ROOT / "scripts" / "folha_filmagens.py")
folha = importlib.util.module_from_spec(spec)
spec.loader.exec_module(folha)
quiet = lambda s: None


def page(n, licence="CC BY 3.0", wide=1920, tall=1080, length=20, files=(480, 1080), title=None):
    return {"title": f"File:{title or f'Owl {n}'}.webm", "videoinfo": [{"width": wide, "height": tall, "duration": length, "url": f"https://x/{n}.webm", "sha1": f"s{n}", "descriptionurl": f"https://c/{n}",
            "extmetadata": {"LicenseShortName": {"value": licence}}, "derivatives": [{"height": h, "src": f"https://x/{n}-{h}.webm", "type": "video/webm"} for h in files]}]}


def test_original_720_is_accepted_and_the_rest_says_why():
    row, _ = folha.ficha(page(1, wide=1280, tall=720, files=(240, 480)))
    assert row["so_original"] and row["arquivo"] == "https://x/1.webm" and row["leve"].endswith("-480.webm")
    assert folha.ficha(page(1, wide=1280, tall=720, files=()))[0]["leve"] == "https://x/1.webm"
    assert folha.ficha(page(1))[0]["arquivo"].endswith("-1080.webm")
    why = [folha.ficha(p)[1] for p in (page(1, "CC BY-SA 4.0"), page(1, wide=640, tall=360), page(1, wide=1280, tall=1280), page(1, length=3), {"title": "File:x"})]
    assert why == ["licença não serve", "menor que 1280x720", "em pé", "duração fora de 5 s a 25 min", "sem dados"]


def test_busy_and_half_answers_are_tried_again_and_every_page_is_read():
    answers = iter([{"error": {"code": "cirrussearch-too-busy-error"}}, {"warnings": {"search": {"*": "The search timed out, only partial results are available"}}, "query": {"pages": {"9": page(9)}}},
                    {"query": {"pages": {"1": page(1), "2": {"title": "File:Owl 2.webm"}}}, "continue": {"vicontinue": "x"}}, {"query": {"pages": {"1": {"title": "File:Owl 1.webm"}, "2": page(2)}}, "continue": {"gsroffset": 25}},
                    {"query": {"pages": {"3": page(3)}}}])
    waits, urls = [], []
    found, gap = folha.procurar("owl", lambda u: urls.append(u) or next(answers), waits.append)
    assert set(found) == {"1", "2", "3"} and gap is None and all(p["videoinfo"] for p in found.values())
    assert waits[:2] == [5, 10] and "gsroffset=25" in urls[-1]


def test_a_category_is_read_with_the_ones_inside_it():
    def get(url):
        if "list=categorymembers" in url:
            return {"query": {"categorymembers": [{"title": "Category:Videos of barn owls"}] if "of+owls" in url else []}}
        return {"query": {"pages": {"1": page(1)} if "of+owls" in url else {"2": page(2)}}} if "nada" not in url else {}
    found, gap = folha.procurar("categoria:Videos of owls", get, quiet)
    assert set(found) == {"1", "2"} and gap is None
    assert folha.procurar("categoria:nada", get, quiet) == ({}, "categoria vazia ou com outro nome")


def owl(n, rights="https://creativecommons.org/licenses/by/2.0/", wide="1280", tall="720"):
    return {"metadata": {"title": f"Owl {n}", "creator": "Ana", "licenseurl": rights}, "files": [{"name": f"o {n}.mov", "width": wide, "height": tall, "length": "20"}, {"name": "o.mp4", "width": "640", "height": "360", "length": "20"}]}


def hit(n, **more):
    size = lambda w, h: {"url": f"https://cdn/{n}-{h}.mp4", "width": w, "height": h}
    return {"id": n, "pageURL": f"https://pixabay.com/videos/id-{n}/", "tags": "owl, bird", "duration": 12, "user": "Bia", "videos": {"large": {"url": "", "width": 0, "height": 0}, "medium": size(1920, 1080), "tiny": size(640, 360)}} | more


def web(url):
    if "commons" in url:
        return {"error": {"code": "cirrussearch-too-busy-error"}} if "Bubo" in url else {"query": {"pages": {"1": page(1), "2": page(2, "CC BY-SA 4.0"), "3": page(1)}}}
    if "advancedsearch" in url:
        by = "https://creativecommons.org/licenses/by/2.0/"
        return {"response": {"numFound": 3, "docs": [{"identifier": "Flickr-1", "licenseurl": by}, {"identifier": "Flickr-2", "licenseurl": by}, {"identifier": "Flickr-3", "licenseurl": by.replace("by", "by-nc")}]}}
    if "metadata" in url:
        return owl(1) if url.endswith("-1") else owl(2, "https://creativecommons.org/licenses/by-nc-nd/2.0/")   # a ficha do item desmente a busca
    return {"totalHits": 2, "hits": [hit(7), hit(8, isAiGenerated=True)]}


def test_every_source_answers_and_licence_is_read_item_by_item(monkeypatch):
    monkeypatch.setattr(folha.cenas, "nasa", lambda *a: [])
    rows, sources = folha.juntar(["pt:coruja", "owl"], web, quiet, {"pixabay": "SEGREDO", "coverr": ""})
    assert [r["id"] for r in rows] == ["commons:Owl 1.webm", "archive:Flickr-1", "pixabay:7"]
    assert sources["archive"]["fora"] == {"licença não serve": 2} and sources["pixabay"]["fora"] == {"feito por IA": 1}
    assert sources["coverr"]["situacao"] == "sem chave" and sources["coverr"]["servem"] is None
    assert all(r["autor"] is not None and r["pagina"] and r["licenca"] for r in rows)
    assert rows[1]["arquivo"].endswith("/Flickr-1/o 1.mov") and rows[2]["leve"].endswith("-360.mp4")


def test_a_fallen_source_is_named_and_never_becomes_zero_nor_shows_the_key(monkeypatch, capsys):
    def down(*a):
        raise OSError("https://pixabay.com/api/videos/?key=SEGREDO")

    def get(url):
        return down() if "pixabay" in url else web(url)
    monkeypatch.setattr(folha.cenas, "nasa", down)
    rows, sources = folha.juntar(["owl", "Bubo bubo"], get, quiet, {"pixabay": "SEGREDO", "coverr": ""})
    assert {r["fonte"] for r in rows} == {"commons", "archive"}
    assert sources["pixabay"]["situacao"] == sources["nasa"]["situacao"] == "CAIU" and sources["pixabay"]["servem"] is None
    assert sources["commons"]["situacao"] == "respondeu em parte" and "busy" in sources["commons"]["faltou"]["Bubo bubo"]
    monkeypatch.setattr(folha, "tentar", lambda *a: 1 / 0)
    assert folha.juntar(["owl"], get, quiet, {"pixabay": "SEGREDO"}, only=("pixabay",))[1]["pixabay"]["situacao"] == "CAIU"
    assert "SEGREDO" not in json.dumps(sources) + "".join(capsys.readouterr())


def test_pixabay_asks_little_and_keeps_the_answer_for_a_day_without_the_key(tmp_path):
    asked = []
    get = lambda url: asked.append(url) or web(url)
    many = ["pt:coruja", "pt:mocho", "owl", "barn owl", "owl flying", "owl head", "Bubo bubo"]
    for _ in range(2):
        folha.do_pixabay(many, get, quiet, "SEGREDO", tmp_path)
    assert len(asked) == 4 and "lang=pt" in asked[0] and "lang=en" in asked[1]
    assert not any("SEGREDO" in p.read_text() + p.name for p in tmp_path.iterdir())
    late = lambda: folha.time.time() + folha.VALIDADE + 1
    assert folha.guardada(tmp_path, "x", lambda: {"hits": [1]}) == folha.guardada(tmp_path, "x", lambda: {"hits": [2]}) == {"hits": [1]} and folha.guardada(tmp_path, "x", lambda: {"hits": [2]}, late) == {"hits": [2]}


# As travas abaixo vieram da PR 477, feita pelo Codex, e foram adaptadas a este programa.
@pytest.mark.parametrize("bad", [{}, {"error": "negado", "hits": []}, {"totalHits": 4, "hits": []}, {"totalHits": 1, "hits": [{"eco": "SEGREDO"}]}])
def test_a_broken_answer_is_not_zero_and_is_never_kept(tmp_path, bad):
    rows, sources = folha.juntar(["owl"], lambda url: bad, quiet, {"pixabay": "SEGREDO"}, tmp_path, ("pixabay",))
    assert not rows and sources["pixabay"]["situacao"] == "CAIU" and sources["pixabay"]["servem"] is None
    assert not list(tmp_path.iterdir()) and "SEGREDO" not in json.dumps(sources)


def test_a_damaged_kept_answer_is_not_zero(tmp_path):
    ask = lambda: folha.juntar(["owl"], web, quiet, {"pixabay": "SEGREDO"}, tmp_path, ("pixabay",))[1]["pixabay"]
    assert ask()["servem"] == 1
    kept, = tmp_path.iterdir()
    kept.write_text(json.dumps({"quando": folha.time.time(), "resposta": {"error": "sem acesso", "hits": [], "totalHits": 0}}))
    assert ask()["situacao"] == "CAIU"


def test_archive_item_without_its_page_is_unknown_and_a_swapped_page_is_out():
    def get(url):
        if "metadata" in url:
            raise TimeoutError
        return web(url)
    assert folha.juntar(["owl"], get, quiet, {}, only=("archive",))[1]["archive"]["servem"] is None
    for wrong in ({"identifier": "Flickr-9"}, {"mediatype": "texts"}, {"creator": ""}):
        item = owl(1)
        item["metadata"] |= wrong
        assert folha.ficha_archive("Flickr-1", item)[1] == "ficha trocada, fechada ou sem autor"


def test_coverr_leaves_paid_and_ai_clips_out():
    free = {"id": "x", "title": "owl", "max_width": 1280, "max_height": 720, "duration": 8, "urls": {"mp4": "https://c/x.mp4"}}
    get = lambda url: {"hits": [free, free | {"id": "y", "is_premium": True}, free | {"id": "z", "is_ai_generated": True}]}
    rows, out, _, _ = folha.do_coverr(["owl"], get, quiet, "SEGREDO")
    assert len(rows) == 1 and rows[0]["autor"] == "Videos by Coverr" and out == {"pago ou feito por IA": 2}


def test_a_phone_video_kept_sideways_is_measured_upright(monkeypatch):
    reply = json.dumps({"format": {"duration": "4.5"}, "streams": [{"width": 1920, "height": 1080, "side_data_list": [{"rotation": -90}]}]})
    monkeypatch.setattr(folha.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, reply))
    assert folha.tamanho("x") == (1080, 1920, 4.5)


def test_when_every_source_falls_the_report_stays_and_the_run_fails(tmp_path, monkeypatch):
    fallen = {"commons": {"situacao": "CAIU", "lidos": None, "servem": None, "fora": {}, "faltou": {"owl": "HTTP 503"}}}
    monkeypatch.setattr(folha, "juntar", lambda *a, **k: ([], fallen))
    assert folha.main(["--saida", str(tmp_path / "s"), "--buscas", "owl", "--confirm-network"]) == 3
    assert "| CAIU | não sei | não sei |" in (tmp_path / "s/folha.md").read_text(encoding="utf-8")


def test_chosen_pages_are_opened_again_with_the_licence_checked():
    links = ["https://commons.wikimedia.org/wiki/File:Owl_1.webm", "https://archive.org/details/Flickr-2", "https://pixabay.com/videos/id-7/"]
    rows, sources = folha.reabrir(links, web, quiet, "SEGREDO")
    assert [r["fonte"] for r in rows] == ["commons", "pixabay"] and all(r["conferir"] for r in rows)
    assert "licença não serve" in json.dumps(sources["archive"]["fora"], ensure_ascii=False) and "SEGREDO" not in json.dumps(sources)
    assert folha.reabrir(links[2:], web, quiet, "")[1]["pixabay"]["situacao"] == "CAIU"
    short = lambda url: {"query": {"pages": {"1": page(1, length=4)}}}
    assert folha.reabrir(links[:1], short, quiet, "")[0] and not folha.ficha(page(1, length=4))[0]   # curta só abre quando alguém pede a página
    assert folha.main(["--saida", "nunca", "--buscas", "owl;pagina:" + links[0], "--confirm-network"]) == 2


def test_only_open_licences_pass():
    ok = [folha.licenca_archive("https://creativecommons.org/" + x) for x in ("licenses/by/2.0/", "publicdomain/zero/1.0/", "publicdomain/mark/1.0/")]
    assert ok == ["CC BY 2.0", "CC0 1.0", "Domínio público 1.0"]
    assert not any(folha.licenca_archive(x) for x in (None, "", "https://creativecommons.org/licenses/by-nc/2.0/", "https://creativecommons.org/licenses/by-sa/2.0/", "https://creativecommons.org/licenses/by-nd/2.0/"))


def test_sample_takes_turns_between_sources():
    rows = [{"fonte": f, "id": f + str(n)} for f in ("commons", "pixabay") for n in range(9)] + [{"fonte": "nasa", "id": "n"}]
    assert [r["id"] for r in folha.escolher(rows, 6)] == ["commons0", "pixabay0", "n", "commons1", "pixabay1", "commons2"]
    assert len(folha.escolher(rows)) == 19


def test_titles_that_name_the_subject_come_first():
    rows = [folha.ficha(page(n, title=t))[0] for n, t in enumerate(("Forest", "A barn owl"))]
    assert folha.ordenar(rows, ["deepcategory:x", "Barn owl"])[0]["titulo"].startswith("A barn owl")


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="sem ffmpeg")
def test_whole_sheet(tmp_path, monkeypatch):
    clip = tmp_path / "clip.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=1280x720:rate=10:duration=8", "-pix_fmt", "yuv420p", str(clip)], check=True)
    rows = [folha.ficha(page(n, length=8))[0] | {"arquivo": str(clip), "fonte": "commons"} for n in (1, 2)]
    monkeypatch.setattr(folha, "juntar", lambda q, **k: (rows, {"commons": {"situacao": "respondeu em parte", "lidos": 2, "servem": 2, "fora": {}, "faltou": {"owl": "parou"}}, "pixabay": {"situacao": "CAIU", "lidos": None, "servem": None, "fora": {}, "faltou": {"owl": "HTTP 503"}}}))
    real = folha.olhar
    monkeypatch.setattr(folha, "olhar", lambda row, folder: real(row, folder, lambda url, target: None if row["n"] == 1 and shutil.copy(clip, target) else "HTTP 404", quiet))
    out = tmp_path / "saida"
    data = folha.montar(["owl"], out)
    names = sorted(str(p.relative_to(out)) for p in out.rglob("*.*"))
    assert names == ["detalhe/001.jpg", "filmagens.json", "folha-01.jpg", "folha.md", "nitido/001.jpg"]
    assert data["videos"][0]["movimento"] and data["videos"][1]["problema"] == "HTTP 404"
    text = (out / "folha.md").read_text(encoding="utf-8")
    assert "1 vídeos abertos, de 2" in text and "falharam:** Wikimedia Commons, Pixabay" in text and "| Pixabay | CAIU | não sei | não sei |" in text and "owl: parou" in text and "HTTP 404" in text and json.loads((out / "filmagens.json").read_text(encoding="utf-8"))["fontes"]
