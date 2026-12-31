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
    assert waits[:2] == [10, 20] and "gsroffset=25" in urls[-1]


def test_what_did_not_answer_is_written_down_and_tried_at_the_end():
    asked = []

    def get(url):
        asked.append(url)
        if "Bubo" in url:
            return {"error": {"code": "cirrussearch-too-busy-error"}}
        return {"query": {"pages": {"1": page(1), "2": page(2, "CC BY-SA 4.0"), "3": page(1)}}}
    rows, out, missing = folha.juntar(["owl", "Bubo bubo"], get, quiet, lambda *a: [])
    assert len(rows) == 1 and out == {"licença não serve": 1, "arquivo idêntico": 1} and "busy" in missing["Bubo bubo"]
    assert sum("Bubo" in u for u in asked) == 2 * (len(folha.ESPERAS) + 1)

    def down(*a):
        raise OSError
    assert "NASA" in folha.juntar(["owl"], get, quiet, down)[2]


def test_titles_that_name_the_subject_come_first():
    rows = [folha.ficha(page(n, title=t))[0] for n, t in enumerate(("Forest", "A barn owl"))]
    assert folha.ordenar(rows, ["deepcategory:x", "Barn owl"])[0]["titulo"].startswith("A barn owl")


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="sem ffmpeg")
def test_whole_sheet(tmp_path, monkeypatch):
    clip = tmp_path / "clip.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=1280x720:rate=10:duration=8", "-pix_fmt", "yuv420p", str(clip)], check=True)
    rows = [folha.ficha(page(n, length=8))[0] | {"arquivo": str(clip)} for n in (1, 2)]
    monkeypatch.setattr(folha, "juntar", lambda q: (rows, {}, {"owl": "parou"}))
    real = folha.olhar
    monkeypatch.setattr(folha, "olhar", lambda row, folder: real(row, folder, lambda url, target: None if row["n"] == 1 and shutil.copy(clip, target) else "HTTP 404", quiet))
    out = tmp_path / "saida"
    data = folha.montar(["owl"], out)
    names = sorted(str(p.relative_to(out)) for p in out.rglob("*.*"))
    assert names == ["detalhe/001.jpg", "filmagens.json", "folha-01.jpg", "folha.md", "nitido/001.jpg"]
    assert data["videos"][0]["movimento"] and data["videos"][1]["problema"] == "HTTP 404"
    text = (out / "folha.md").read_text(encoding="utf-8")
    assert "1 vídeos com licença livre" in text and "owl: parou" in text and "HTTP 404" in text and json.loads((out / "filmagens.json").read_text(encoding="utf-8"))["faltou"]
