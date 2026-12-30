"""Modo salmo do motor: dados, tempos e desenho. Sem rede e sem modelo."""
import copy
import json
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
from vbp.motor import salmos  # noqa: E402

FILES = sorted((Path(__file__).resolve().parents[1] / "docs/mvp3/salmos").glob("*.json"))
GOOD = json.loads(FILES[0].read_text(encoding="utf-8"))


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_todo_salmo_guardado_passa_na_conferencia(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    assert salmos.check(data) == []
    line = salmos.times(data)
    assert all(a < b for a, b in line["trechos"]) and all(x[1] < y[0] for x, y in zip(line["trechos"], line["trechos"][1:]))
    assert 45 <= line["total"] <= 100


@pytest.mark.parametrize("change, word", [
    (lambda d: d.update(cenario="espaço"), "cenário"), (lambda d: d["trechos"][0].update(luz="neon"), "luz"), (lambda d: d["trechos"][0].update(acao="voa"), "ação"),
    (lambda d: d["trechos"][0].update(pausa=9), "pausa"), (lambda d: d["trechos"][-1].update(luz="noite"), "amanhecer"), (lambda d: [p.pop("forte", None) for p in d["trechos"]], "forte"),
    (lambda d: d["trechos"][2].update(fala="palavra " * 30), "longo"), (lambda d: d.pop("traducao"), "traducao"), (lambda d: d.pop("credito"), "credito"), (lambda d: d["retencao"].update(resposta="isto não está no texto"), "")])
def test_recusa_o_que_nao_sabe_fazer(change, word):
    data = copy.deepcopy(GOOD)
    change(data)
    errors = salmos.check(data)
    assert errors and any(word in e for e in errors)


def test_do_escuro_para_a_luz():
    data = json.loads(next(p for p in FILES if p.stem == "salmo-121").read_text(encoding="utf-8"))
    line = salmos.times(data)
    light = lambda t: float(salmos.mood(data, line, t)[0][:2].mean())  # noqa: E731
    dark = next(a for p, (a, _) in zip(data["trechos"], line["trechos"]) if p["luz"] == "vale")
    assert light(dark + 4) < .3 < light(line["total"] - 1)
    assert all(salmos.mood(data, line, t)[1]["chuva"] == 0 for t in range(0, int(line["total"]), 3))   # sem tempestade, sem chuva


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_desenha_em_tela_cheia_com_texto_legivel(path):
    for name in ("cv2", "cairocffi", "PIL"):
        pytest.importorskip(name)
    data = json.loads(path.read_text(encoding="utf-8"))
    stage = salmos.Palco(data, salmos.times(data))
    assert min(stage.contrast) >= 4.5
    middle = stage.line["trechos"][2][0] + 1
    frame = stage.frame(middle)
    assert frame.shape == (1080, 1920, 3) and np.abs(frame.astype(int) - stage.frame(middle + .5)).mean() > .1


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_trilha_calma(path):
    """Limites tirados da trilha escolhida em 30/12; a recusada passava dos dois."""
    pytest.importorskip("cv2")
    data = json.loads(path.read_text(encoding="utf-8"))
    sound = salmos.score(data, salmos.times(data)).mean(1)
    assert np.isfinite(sound).all() and np.abs(sound).max() < 1.2
    if any(p["luz"] == "tempestade" for p in data["trechos"]):   # a chuva é aguda por natureza
        return
    power, freq = np.abs(np.fft.rfft(sound)) ** 2, np.fft.rfftfreq(len(sound), 1 / salmos.R)
    assert power[freq > 1000].sum() / power.sum() < .005
    step = salmos.R // 20
    level = np.sqrt((sound[:len(sound) // step * step].reshape(-1, step) ** 2).mean(1))
    wave, f = np.abs(np.fft.rfft(level / level.mean() - 1)) / len(level), np.fft.rfftfreq(len(level), .05)
    assert np.sqrt((wave[(f > 1) & (f < 8)] ** 2).sum() * 2) < .1


def test_montagem_nao_corta_o_fim(monkeypatch, tmp_path):
    """Em 30/12 a junção de som e imagem perdeu 0,2 s no GitHub."""
    import shutil
    import subprocess
    for name in ("cv2", "cairocffi", "PIL"):
        pytest.importorskip(name)
    if not shutil.which("ffmpeg"):
        pytest.skip("precisa do FFmpeg")
    from scripts import mvp3_salmos as cli

    def quick(stage, target):
        count = round(stage.line["total"] * salmos.FPS)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s=1920x1080:r={salmos.FPS}", "-frames:v", str(count), "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(target)], check=True)
        return count
    monkeypatch.setattr(salmos, "render", quick)
    assert cli.make(GOOD, tmp_path)["volume"].startswith("-")
    assert (tmp_path / "relatorio.md").exists() and (tmp_path / "dossie.json").exists()


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_versiculo_de_uso_livre_com_credito_na_tela(path):
    for name in ("cv2", "cairocffi", "PIL"):
        pytest.importorskip(name)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert "Bíblia Livre" in data["credito"] and "CC BY 4.0" in data["credito"] and data["referencia"] in data["credito"]
    stage = salmos.Palco(data, salmos.times(data))
    end = stage.line["total"] - 2
    assert np.abs(stage.frame(end)[-90:].astype(int) - stage.frame(end, texts=False)[-90:]).mean() > 10
