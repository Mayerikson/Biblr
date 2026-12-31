import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("conferir_tema", ROOT / "scripts" / "conferir_tema.py")
conferir = importlib.util.module_from_spec(spec)
spec.loader.exec_module(conferir)
NOW = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)
SCENES = [{"nome": "obsidiana", "buscas": ["obsidian"], "mostra": "black volcanic glass", "palavras": ["obsidian", "volcanic glass"], "principal": True},
          {"nome": "lava", "buscas": ["lava"], "mostra": "flowing molten lava", "palavras": ["lava"], "principal": False}]
NO_DEMAND = {"artigos": {}, "leitura": {}, "em_alta": [], "erro": None}


def video(n, title, scene=0):
    return {"id": f"commons:{title}{n}", "titulo": title, "autor": f"autor {n}", "licenca": "CC BY 4.0", "pagina": f"https://commons.wikimedia.org/wiki/File:{n}.webm", "descricao": "",
            "miniatura": "https://upload.wikimedia.org/x.jpg", "leve": "https://x/y.webm", "duracao": 20.0, "buscada": scene}


def answers(per_scene, failed=0, lost=0):
    rows = [{"cenas": [n], "autor": f"a{n}{k}"} for n, total in enumerate(per_scene) for k in range(total)] + [{"sem_resposta": True}] * lost + [{"recusa": "x"}]
    return conferir.verdict(SCENES, rows, ["commons: lava (Busy)"] * failed, None, NO_DEMAND)[0]


@pytest.mark.parametrize("counts,failed,lost,expected", [((6, 6), 0, 0, "SERVE"), ((2, 10), 0, 0, "SERVE"), ((1, 11), 0, 0, "SERVE COM RISCO"), ((3, 3), 0, 0, "SERVE COM RISCO"), ((3, 2), 0, 0, "NÃO SERVE"),
                                                         ((0, 30), 0, 0, "NÃO SERVE"), ((0, 0), 0, 0, "NÃO SERVE"), ((0, 0), 1, 0, "NÃO DEU PARA CONFERIR"), ((1, 1), 0, 5, "NÃO DEU PARA CONFERIR"),
                                                         ((6, 6), 1, 5, "SERVE")])
def test_answer_follows_the_fixed_rule_and_silence_is_never_zero(counts, failed, lost, expected):
    assert answers(counts, failed, lost) == expected


def test_brand_makes_a_good_theme_risky():
    rows = [{"cenas": [n % 2], "autor": "a"} for n in range(20)]
    answer, why = conferir.verdict(SCENES, rows, [], "Minecraft", NO_DEMAND)
    assert answer == "SERVE COM RISCO" and "Minecraft" in why[0]


def test_brand_must_be_in_the_theme_and_founder_scenes_keep_their_names():
    reply = {"cenas": [SCENES[0] | {"nome": "outro", "principal": False}, SCENES[1]], "artigo": "Obsidiana", "marca": "Minecraft"}
    got = conferir.plan("Obsidiana do Minecraft na vida real", ["pedra preta", "lava"], lambda *a: reply)
    assert [s["nome"] for s in got["cenas"]] == ["pedra preta", "lava"] and got["marca"] == "Minecraft" and got["cenas"][0]["principal"]
    assert conferir.plan("Como nasce a obsidiana", [], lambda *a: reply)["marca"] is None
    with pytest.raises(RuntimeError):
        conferir.plan("Como nasce a obsidiana", ["a b c", "lava", "cinza"], lambda *a: reply)


def test_similar_word_is_not_enough_and_the_blind_look_never_hears_the_theme(tmp_path):
    rows = [video(1, "Lava lamp"), video(2, "Obsidian flow"), video(3, "Black rock"), video(4, "Minecraft obsidian"), video(5, "Lava at Kilauea")]
    seen = [("a colorful lamp", "real"), ("shiny black rock", "real"), ("shiny black rock", "real"), ("purple blocks", "animation"), ("glowing lava", "real")]
    for row, (text, kind) in zip(rows, seen):
        row["olhar"] = {"ve": text, "coisas": [], "tipo": kind}
    conferir.judge(SCENES, rows, lambda *a: {"videos": [{"n": 1, "scenes": [], "why": "é um abajur"}, {"n": 2, "scenes": [1]}, {"n": 3, "scenes": [1]}, {"n": 4, "scenes": [2, 9]}]})
    assert [r.get("cenas") for r in rows] == [None, [0], None, None, [1]]
    assert rows[0]["recusa"] == "é um abajur" and "nem o arquivo confirmam" in rows[2]["recusa"] and "jogo" in rows[3]["recusa"]
    image, prompts = tmp_path / "a.jpg", []
    from PIL import Image
    Image.new("RGB", (20, 20)).save(image)
    conferir.blind(image, lambda prompt, *a: prompts.append(prompt) or {"see": "x", "kind": "real"})
    assert not any(w in prompts[0].lower() for w in ("obsidian", "lava", "theme", "title:"))


def test_missing_judgement_is_silence_not_refusal():
    row = video(1, "Obsidian") | {"olhar": {"ve": "rock", "coisas": [], "tipo": "real"}}
    conferir.judge(SCENES, [row], lambda *a: {"videos": []})
    assert row["sem_resposta"] and "recusa" not in row and "cenas" not in row


def test_search_counts_each_video_once_and_records_a_silent_archive():
    def commons(query, kind, limit):
        return [video(1, "A"), video(2, query)]

    def nasa(query, kind, limit):
        raise OSError("fora do ar")
    rows, failed = conferir.search(SCENES, (commons, nasa), 0)
    assert len(rows) == 3 and len(failed) == 2 and failed[0].startswith("nasa: obsidian")
    assert [r["buscada"] for r in conferir.queue([video(k, "x", k // 5) for k in range(10)], SCENES, 4)] == [0, 1, 0, 1]
    assert conferir.queue([video(1, "Sofa"), video(2, "Obsidian")], SCENES, 1)[0]["titulo"] == "Obsidian"


def fake(accept):
    def think(prompt, temperature=0, images=None):
        if "documentário curto" in prompt:
            return {"cenas": SCENES, "artigo": "Obsidiana", "marca": ""}
        if images:
            return {"see": "obsidian and lava rock", "things": ["rock"], "kind": "real"}
        return {"videos": [{"n": n, "scenes": [n % 2 + 1] if accept else [], "why": "outra coisa"} for n in range(1, 7)]}
    return think


@pytest.mark.parametrize("accept,answer", [(True, "SERVE"), (False, "NÃO SERVE")])
def test_whole_check_hands_the_theme_over_only_when_it_works(tmp_path, accept, answer):
    from PIL import Image

    def make(row, target):
        Image.new("RGB", (448, 756)).save(target)
        return True
    cfg = conferir.radar.config()
    theme = conferir.radar.handoff(cfg, NOW, typed="Como nasce a obsidiana?")
    keys = list(theme)
    read = lambda *a: NO_DEMAND | {"artigos": {"pt": "https://pt.wikipedia.org/wiki/Obsidiana"}, "leitura": {"pt": {"por_dia": 120, "por_milhao": 5, "mudanca": 10}}}
    conferir.find(theme, [], tmp_path, fake(accept), (lambda q, k, n: [video(i, q) for i in range(8)],), 0)
    conferir.see_part(tmp_path, 1, 1, fake(accept), make, rest=lambda: None)
    data = conferir.join(cfg, theme, tmp_path, NOW, "99", read)
    text = (tmp_path / "tema.md").read_text(encoding="utf-8")
    assert data["resposta"] == answer and text.startswith(f"# {answer}\n") and "120 leituras por dia" in text and (tmp_path / "quadros.jpg").is_file()
    assert (tmp_path / "tema.json").exists() is accept and ("```text" in text) is accept
    if accept:
        saved = json.loads((tmp_path / "tema.json").read_text(encoding="utf-8"))
        assert list(saved) == keys and saved["filmagens_livres"] == data["confirmadas"] == 16 and "execução 99" in saved["origem"] and saved["risco"] is None


def test_time_limit_leaves_the_rest_marked(tmp_path):
    rows, ticks = [video(n, "x") for n in range(4)], iter(range(0, 10_000, 100))
    conferir.look(rows, tmp_path / "q", 50, lambda i: {}, lambda r, t: True, lambda: next(ticks))
    assert all(r["nao_olhado"] for r in rows)


def test_fields_are_checked_before_any_network(tmp_path, capsys):
    assert conferir.main(["--saida", str(tmp_path / "a"), "--tema", "oi", "--so-validar"]) == 2
    assert conferir.main(["--saida", str(tmp_path / "a"), "--tema", "Um tema bom", "--cenas", "a,b,c,d,e,f,g", "--so-validar"]) == 2
    assert conferir.main(["--saida", str(tmp_path / "a"), "--tema", "Um tema bom", "--cenas", "lava, rocha", "--so-validar"]) == 0
    assert conferir.main(["--saida", str(tmp_path / "a"), "--tema", "Um tema bom"]) == 2 and "confirm-network" in capsys.readouterr().err


def test_commons_video_is_downloaded_once_and_erased(tmp_path, monkeypatch):
    from PIL import Image
    got, used = [], []

    def baixar(url, target):
        got.append(url)
        target.write_bytes(b"x")
        return True

    def frame(source, at, target):
        used.append(source)
        Image.new("RGB", (448, 252)).save(target)
        return True
    monkeypatch.setattr(conferir.elenco, "baixar", baixar)
    monkeypatch.setattr(conferir.cenas, "frame", frame)
    assert conferir.sheet(video(1, "Lava"), tmp_path / "001.jpg")
    assert len(got) == 1 and len(used) == 3 and not any(u.startswith("http") for u in used)
    assert [p.name for p in tmp_path.iterdir()] == ["001.jpg"]
    monkeypatch.setattr(conferir.elenco, "baixar", lambda *a: False)
    assert conferir.sheet(video(1, "Lava"), tmp_path / "002.jpg") is False and len(used) == 3


def test_busy_search_is_tried_again_at_the_end(monkeypatch):
    monkeypatch.setattr(conferir.time, "sleep", lambda s: None)
    calls = []

    def commons(query, kind, limit):
        calls.append(query)
        if calls == ["obsidian"]:
            raise conferir.cenas.Busy("busy")
        return [video(1, query)]
    rows, failed = conferir.search(SCENES, (commons,))
    assert calls == ["obsidian", "lava", "obsidian"] and failed == [] and len(rows) == 2


def test_the_file_title_never_reaches_the_comparison_and_one_video_can_serve_two_scenes():
    row, prompts = video(1, "Fish Trap farm") | {"olhar": {"ve": "lava over obsidian", "coisas": [], "tipo": "real"}}, []
    conferir.judge(SCENES, [row], lambda prompt, *a: prompts.append(prompt) or {"videos": [{"n": 1, "scenes": [1, 2]}]})
    assert "Fish Trap" not in prompts[0] and row["cenas"] == [0, 1]
    assert "Só 1 filmagem" in conferir.verdict(SCENES, [row], [], None, NO_DEMAND)[1][0]


def test_two_machines_split_the_videos_and_a_lost_one_is_not_a_zero(tmp_path):
    from PIL import Image
    looks, rests = [], []

    def make(row, target):
        Image.new("RGB", (448, 756)).save(target)
        return True

    def think(prompt, temperature=0, images=None):
        looks.extend([1] if images else [])
        return fake(True)(prompt, temperature, images)
    cfg = conferir.radar.config()
    theme = conferir.radar.handoff(cfg, NOW, typed="Como nasce a obsidiana?")
    conferir.find(theme, [], tmp_path, think, (lambda q, k, n: [video(i, q) for i in range(8)],), 0)
    see = lambda part: conferir.see_part(tmp_path, part, 2, think, make, rest=lambda: rests.append(len(looks)))
    join = lambda: conferir.join(cfg, dict(theme), tmp_path, NOW, "99", lambda *a: NO_DEMAND)
    assert join()["resposta"] == conferir.SEM   # nenhuma máquina voltou
    assert len(see(1)) == 8 and rests == [4, 8, 8]
    half = join()
    assert half["confirmadas"] == 8 and sum(bool(v.get("nao_olhado")) for v in half["videos"]) == 8 and "8 vídeo(s) ficaram sem olhar" in " ".join(half["avisos"])
    see(2)
    data = join()
    assert len(looks) == 16 and data["confirmadas"] == 16 and data["memoria_minima"] > 0 and [v["n"] for v in data["videos"]] == list(range(1, 17))
    with pytest.raises(ValueError):
        conferir.join(cfg, theme | {"tema": "Outro tema"}, tmp_path, NOW)


def test_a_title_that_names_the_scene_earns_a_second_look_but_never_confirms_alone(tmp_path):
    from PIL import Image
    names = ("Obsidian rock formation", "Obsidian phone launch", "Mountain walk", "Obsidian map")
    rows = [video(n, t) | {"n": n, "recusa": "x", "olhar": {"ve": "dark rock", "coisas": [], "tipo": "text" if "map" in t else "real"}} for n, t in enumerate(names, 1)]
    for row in rows:
        Image.new("RGB", (20, 20)).save(tmp_path / f"{row['n']:03d}.jpg")
    asked = []

    def think(prompt, temperature, images):
        asked.append(prompt)
        return {"visible": "x", "frames": 2 if "formation" in prompt else 1}
    conferir.second_look(SCENES, rows, tmp_path, think)
    assert len(asked) == 2 and rows[0]["cenas"] == [0] and "recusa" not in rows[0]
    assert all("cenas" not in r and r["recusa"] == "x" for r in rows[1:])
    conferir.second_look(SCENES, rows, tmp_path, lambda *a: {})
    assert rows[1]["recusa"] == "x"


def test_every_answer_has_a_size_limit_and_memory_keeps_the_lowest_reading(monkeypatch):
    sizes = []
    monkeypatch.setattr(conferir, "ask", lambda prompt, t, images, limit: sizes.append(limit) or {})
    conferir.curto("compare")
    conferir.curto("Um documentário curto vai responder")
    assert sizes == [conferir.critico.RESPOSTA, conferir.critico.RESPOSTA * 2]
    values = iter([5.0, 1.5, 4.0, 6.0])
    memory = conferir.Memoria(lambda: next(values))
    memory.sample()
    memory.sample()
    assert memory.take() == 1.5 and memory.take() == 6.0
