"""Crítico do motor: o que reprova, o que só avisa, o que não se aplica e o que não deu para conferir. Sem rede e sem modelo."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts import mvp7_motor as cli
from vbp.motor import critico as c

SEEN = {"mostra": "a cat on grass", "acao": "walking", "animais": ["domestic cat"], "certeza": True, "desenho": False, "aparencia": "orange"}
SAME = {"picture": "same", "file": "same", "action": "yes"}


def piece(theme="Por que o gato cai em pé?", lines=("Gatos quase nunca caem de cara.", "O corpo gira no ar.", "Mas como eles conseguem?", "A coluna dobra muito."), **extra):
    scenes = [{"n": n, "fala": x, "mostrar": "", "passo": None, "inicio": (n - 1) * 3.0, "fim": n * 3.0, "tipo": "video", "id": f"id{n}", "elenco": None, "arquivo": "Cat walking"} for n, x in enumerate(lines, 1)]
    return {"tipo": "folha", "titulo": "A queda do gato", "tema": theme, "voz": True, "cenas": scenes, "legendas": [], "video": None, "total": 3.0 * len(scenes), "nota": None} | extra


def views(p, **by):
    return {s["n"]: [SEEN | by.get(f"c{s['n']}", {})] * 2 for s in p["cenas"]}


def test_assunto_claramente_errado_reprova_e_duvida_so_avisa():
    p = piece()
    fine = {s["n"]: SAME for s in p["cenas"]}
    assert c.assunto(p, views(p), fine) == (c.OK, [])
    assert c.assunto(p, views(p, c2={"animais": ["dog"]}), fine)[0] == c.REPROVA                          # dois olhares, bicho sem parentesco
    assert c.assunto(p, views(p, c2={"animais": ["serval"]}), fine)[0] == c.AVISO                         # a IA já confundiu gato com serval
    assert c.assunto(p, views(p, c2={"animais": ["dog"], "certeza": False}), fine)[0] == c.OK
    one = views(p) | {2: [SEEN | {"animais": ["dog"]}]}
    assert c.assunto(p, one, fine)[0] == c.AVISO                                                          # um olhar só não basta
    p["cenas"][2]["arquivo"] = "Cheetah running at the zoo"
    status, found = c.assunto(p, views(p), fine)
    assert status == c.REPROVA and found[0]["cena"] == 3 and "guepardo" in found[0]["porque"] and "trocar" in found[0]["fazer"]
    p["cenas"][2]["fala"] = "Bem mais devagar que um guepardo."                                           # a fala pede o outro bicho
    assert c.assunto(p, views(p), fine)[0] == c.OK


def test_tema_sem_animal_so_avisa():
    p = piece("Por que o céu fica vermelho?", titulo="O céu vermelho")
    rows = {s["n"]: SAME for s in p["cenas"]}
    assert c.assunto(p, views(p), rows | {1: SAME | {"picture": "different"}})[0] == c.AVISO
    assert c.assunto(p, views(p), rows | {1: SAME | {"picture": "different", "file": "different"}})[0] == c.AVISO   # três alarmes falsos na folha do céu vermelho


def test_cena_que_ninguem_viu_nao_passa():
    p = piece()
    seen = views(p)
    del seen[4]
    rows = {n: SAME for n in seen}
    assert c.assunto(p, seen, rows)[0] == c.NAO_CONFERIDO
    assert c.parecer(p, dict.fromkeys(c.REGRAS, (c.OK, [])) | {"assunto": c.assunto(p, seen, rows)}, seen)["resultado"] == c.SEM_RESPOSTA


def test_misturar_filmagem_e_animacao_pode_mas_personagem_nao_muda():
    moon = piece("A Lua está indo embora", titulo="A Lua")
    assert c.personagem(moon, views(moon, c1={"animais": [], "desenho": True})) == (c.NAO_SE_APLICA, [])
    cat = piece()
    assert c.personagem(cat, views(cat)) == (c.NAO_SE_APLICA, [])                                         # vários gatos reais não são defeito
    status, found = c.personagem(cat, views(cat, c1={"desenho": True}, c2={"desenho": True}, c3={"desenho": True}))
    assert status == c.REPROVA and [f["cena"] for f in found] == [4]
    for s in cat["cenas"]:
        s["elenco"] = "autor|cinza" if s["n"] != 2 else "autor|preto"
    assert [f["cena"] for f in c.personagem(cat, views(cat))[1]] == [2]


def test_resposta_antes_da_pergunta_avisa():
    p = piece()
    status, found = c.resposta(p, lambda q: {"line": 2})
    assert status == c.AVISO and found[0]["cena"] == 2 and "cena 3" in found[0]["porque"]
    assert c.resposta(p, lambda q: {"line": 4})[0] == c.OK
    assert c.resposta(p, lambda q: None)[0] == c.resposta(p, lambda q: {"line": 9})[0] == c.NAO_CONFERIDO
    assert c.resposta(piece(lines=["Gatos caem.", "O corpo gira."]), lambda q: {"line": 1})[0] == c.NAO_SE_APLICA


def test_regras_de_medida_so_avisam():
    p = piece(tipo="video", titulo="O Segredo da Queda", legendas=[(1.5, 2.0, "a"), (5.0, 11.9, "b")])
    for s in p["cenas"][:3]:
        s["tipo"] = "image"
    p["cenas"][3] |= {"id": "id1", "fala": "Gatos quase nunca caem de cara no chão."}
    got = [c.comeco(p), c.silencio(p, [(6.0, 1.2), (11.2, .8)]), c.parada(p, [(3.0, 2.5)]), c.ritmo(p, [(0, 6)]), c.final(p, -12.0), c.molde(p), c.repeticao_imagem(p, {}), c.repeticao_fala(p)]
    assert [s for s, _ in got] == [c.AVISO] * 6 + [c.NAO_CONFERIDO, c.AVISO]
    assert len(got[1][1]) == 2 and len(got[2][1]) == 3 and len(got[4][1]) == 2                            # silêncio do fim não conta
    assert {k for k, (_, worst, _) in c.REGRAS.items() if worst == c.REPROVA} == {"assunto", "personagem"}
    with pytest.raises(ValueError):                                                                       # nem por engano no código
        c.parecer(p, dict.fromkeys(c.REGRAS, (c.OK, [])) | {"ritmo": (c.REPROVA, [c.achado("ritmo", 1, "x", "y", c.REPROVA)])}, {})


def test_camera_calma_avisa_e_filmagem_so_conta_o_tranco():
    p, calm = piece(tipo="video"), {"zoom": .016, "deslocamento": .003, "tranco": 0.0}
    for s in p["cenas"][:3]:
        s["tipo"] = "image"
    assert c.camera_calma(p, [calm] * 4) == (c.OK, [])
    assert c.camera_calma(p, [calm | {"zoom": .04, "deslocamento": .04}] * 4)[0] == c.OK                   # o teto pedido pelo Founder
    wild = calm | {"zoom": .24, "deslocamento": .21, "tranco": .049}
    status, found = c.camera_calma(p, [wild, wild, calm, wild])
    assert status == c.AVISO and len(found) == 3
    assert "cenas 1, 2)" in found[0]["porque"] and "24%" in found[0]["porque"] and "cenas 1, 2, 4)" in found[2]["porque"]
    assert c.camera_calma(p, [calm, None, None, calm])[0] == c.NAO_CONFERIDO


def test_medida_da_camera_acha_zoom_deslocamento_e_tranco(tmp_path):
    cv2 = pytest.importorskip("cv2")
    import numpy as np
    wall = lambda seed: cv2.resize(np.random.default_rng(seed).integers(0, 255, (54, 96, 3), dtype=np.uint8), (1280, 720), interpolation=cv2.INTER_CUBIC)
    out = cv2.VideoWriter(str(tmp_path / "v.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 30, (640, 360))
    for seed, grow, walk, jolt in ((1, 0, 0, 0), (2, .20, 0, .05), (3, 0, .10, 0)):
        for k in range(90):
            scale = .5 * (1 + grow * k / 89) * (1 + jolt * np.exp(-k / 2.6))
            m = np.float32([[scale, 0, 320 - 640 * scale + walk * 640 * k / 89], [0, scale, 180 - 360 * scale]])
            out.write(cv2.warpAffine(wall(seed), m, (640, 360), borderMode=cv2.BORDER_REFLECT))
    out.release()
    still, zoom, walk = c.camera(tmp_path / "v.mp4", [{"inicio": 3.0 * n + (.12 if n else 0), "fim": 3.0 * n + 3.12 * (n < 2) + 3.0 * (n == 2)} for n in range(3)])
    assert still["zoom"] < .01 and still["deslocamento"] < .01 and still["tranco"] < .01
    assert zoom["zoom"] == pytest.approx(.20, abs=.04) and zoom["tranco"] == pytest.approx(.05, abs=.015)
    assert walk["deslocamento"] == pytest.approx(.10, abs=.02) and walk["zoom"] < .01 and walk["tranco"] < .01


def test_imagem_repetida(tmp_path):
    from PIL import Image
    p = piece()
    for n, (color, turn) in enumerate((("red", 90), ("blue", 90), ("red", 270), ("red", 90)), 1):         # a 2 tem a mesma forma e outra cor
        mask = Image.linear_gradient("L").rotate(turn)
        Image.composite(Image.new("RGB", mask.size, color), Image.new("RGB", mask.size, "black"), mask).resize((320, 180)).save(tmp_path / f"{n}.png")
    status, found = c.repeticao_imagem(p, {n: tmp_path / f"{n}.png" for n in (1, 2, 3, 4)})
    assert status == c.AVISO and [f["cena"] for f in found] == [4]


def test_legenda_vira_tempo_de_cada_trecho(tmp_path):
    (tmp_path / "l.srt").write_text("1\n00:00:00,250 --> 00:00:01,900\nGatos quase nunca\n\n2\n00:00:01,900 --> 00:00:02,700\ncaem.\n\n3\n00:00:03,000 --> 00:00:04,000\nO corpo gira.\n", encoding="utf-8")
    rows = c.legendas(tmp_path / "l.srt")
    assert c.tempos(["Gatos quase nunca caem.", "O corpo gira."], rows, 5.0) == [(0.0, 3.0), (3.0, 5.0)]
    with pytest.raises(ValueError):
        c.tempos(["Gatos quase nunca caem.", "Outra frase bem maior aqui."], rows, 5.0)


@pytest.fixture
def psalm(tmp_path):
    """Salmo de mentira: sem voz, desenho contínuo, com som até o fim."""
    if not shutil.which("ffmpeg"):
        pytest.skip("precisa do FFmpeg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=10:d=8", "-f", "lavfi", "-i", "sine=f=220:d=8", "-shortest", str(tmp_path / "video.mp4")], check=True)
    data = {"titulo": "Salmo 91: quando o medo vem", "trechos": [{"fala": "De noite, o medo parece maior."}, {"fala": "Ele não dorme."}]}
    old = {"video_sha256": hashlib.sha256((tmp_path / "video.mp4").read_bytes()).hexdigest(), "dados": data, "tempos": {"trechos": [[.5, 4], [4, 7]], "total": 8}, "nota_do_founder": 4}
    (tmp_path / "dossie.json").write_text(json.dumps(old), encoding="utf-8")
    return tmp_path


def test_video_sem_voz_nao_usa_regra_de_fala(psalm, monkeypatch):
    monkeypatch.setattr(c, "cortes", lambda video: [])
    asked = []
    review = c.criticar(psalm, lambda p: dict(SEEN, animais=[]), lambda q: asked.append(q) or {"scenes": [{"n": 1} | SAME, {"n": 2} | SAME]})
    spoken = [k for k, (_, _, voice) in c.REGRAS.items() if voice]
    assert all(review["regras"][k] == c.NAO_SE_APLICA for k in spoken) and review["resultado"] == c.PASSOU and review["nota_do_founder"] == 4
    assert review["regras"]["final"] == c.AVISO                                                           # o som não some no fim
    page = c.relatorio(review, "123")
    assert page.startswith("# PASSOU") and "NÃO SE APLICA" in page and "Passou não quer dizer bom" in page


def test_ia_fora_do_ar_nao_vira_passou(psalm, monkeypatch):
    monkeypatch.setattr(c, "cortes", lambda video: [])
    assert c.criticar(psalm, lambda p: None, lambda q: None)["resultado"] == c.SEM_RESPOSTA


def test_dossie_de_outro_video_e_recusado(psalm):
    with (psalm / "video.mp4").open("ab") as f:
        f.write(b"x")
    with pytest.raises(ValueError, match="outro vídeo"):
        c.ler(psalm)


def test_lacre_nao_conta_o_resultado(psalm, monkeypatch, capsys):
    monkeypatch.setattr(c, "cortes", lambda video: [])
    monkeypatch.setattr(c, "olhar", lambda p: SEEN)
    review = {"titulo": "Gato", "resultado": c.NAO_PASSOU, "achados": [c.achado("assunto", 8, "guepardo", "troque", c.REPROVA)]}
    monkeypatch.setattr(c, "criticar", lambda folder: review)
    monkeypatch.setattr("sys.argv", ["mvp7_motor.py", "criticar", str(psalm), "--lacrar", "--origem", "9"])
    assert cli.main() == 0
    said = capsys.readouterr().out + (psalm / "critica.md").read_text(encoding="utf-8")
    assert not any(w in said for w in ("PASSOU", "guepardo", "REPROVA", "cena 8")) and not (psalm / "critica.json").exists()
    assert hashlib.sha256((psalm / "critica-lacrada.json").read_bytes()).hexdigest() in said and "sem nota" in said


def test_medidas_do_video(tmp_path):
    if not shutil.which("ffmpeg"):
        pytest.skip("precisa do FFmpeg")
    pytest.importorskip("cv2")
    video = tmp_path / "v.mp4"   # 4 s vivos, 7 s congelados; som só nos 3 primeiros segundos
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=10:d=4", "-f", "lavfi", "-i", "sine=f=220:d=3", "-vf", "tpad=stop_mode=clone:stop_duration=7", "-af", "apad=whole_dur=11", "-t", "11", str(video)], check=True)
    assert abs(c.duracao(video) - 11) < .3
    (start, length), = c.congelados(video)
    assert 3.5 < start < 4.5 and length > 6
    assert c.silencios(video)[0][0] == pytest.approx(3, abs=.2) and c.som_final(video, 11) < -60
    assert c.mesmice(video, [0.0, 11.0]) and c.quadro(video, 1, tmp_path / "q.jpg", {"numero": True}).stat().st_size > 1000


def test_folha_e_lida_com_o_nome_do_arquivo(tmp_path):
    part = {"fala": "O céu fica vermelho.", "mostrar": "red sky"}
    (tmp_path / "roteiro.json").write_text(json.dumps({"trechos": [part]}))
    (tmp_path / "candidatas.json").write_text(json.dumps([[{"id": "a", "titulo": "Sunset.webm", "descricao": "Red sunset", "tipo": "video"}]]))
    (tmp_path / "storyboard.json").write_text(json.dumps({"titulo": "Céu", "tema": "céu vermelho", "cenas": [{"trecho": 0, "fala": part["fala"], "segundos": 7.0, "escolhida": "a", "tipo": "video", "titulo": "Sunset.webm", "quadro": "c1-2.jpg"}]}))
    p = c.ler(tmp_path)
    assert p["tipo"] == "folha" and p["cenas"][0]["arquivo"] == "Sunset.webm . Red sunset" and p["cenas"][0]["quadros"] == [tmp_path / "miniaturas/c1-2.jpg"]
    assert c.ritmo(p, [])[0] == c.AVISO
    review = c.criticar(tmp_path, lambda q: SEEN, lambda q: None)                                          # miniatura ausente
    assert review["resultado"] == c.SEM_RESPOSTA and review["regras"]["silencio"] == review["regras"]["final"] == c.NAO_SE_APLICA
