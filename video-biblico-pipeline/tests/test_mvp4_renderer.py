import json
import shutil
import subprocess

import pytest

from labs.mvp4 import renderer as rd

SRT = "1\n00:00:00,000 --> 00:00:01,000\nO vidro estala.\n\n2\n00:00:01,000 --> 00:00:02,000\nEla olha,\n\n3\n00:00:02,000 --> 00:00:03,500\ne respira.\n"
SCENES = [
    {"id": 1, "texto": "O vidro estala.", "seed": 5, "quadro": {"imagem": "A glass jar.", "pessoas": 0}},
    {"id": 2, "texto": "Ela olha, e respira.", "seed": 6,
     "quadro": {"imagem": "The protagonist by a window.", "pessoas": 1, "protagonista": "Woman, 30s."}},
]
def good(scene, clips):
    return json.dumps(MOVE | {"acoes": [f"She slowly turns her head toward the light, step {n}." for n in range(clips)]})


MOVE = {"parado": "Both hands stay still on the table.",
                   "fundo": "The flame flickers softly behind her."}


@pytest.fixture
def studio(tmp_path):
    folder = tmp_path / "studio"
    folder.mkdir()
    (folder / "storyboard.json").write_text(json.dumps({"titulo": "Teste", "cenas": SCENES}), encoding="utf-8")
    (folder / "legendas.srt").write_text(SRT, encoding="utf-8")
    for number in (1, 2):
        (folder / f"cena_{number:03}.png").write_bytes(bytes([number]) * 10)
    return folder


def test_scenes_follow_the_narration_already_heard():
    assert rd.timing(SCENES, rd.cues(SRT), 3.8) == [(0.0, 1.0), (1.0, 3.8)]


def test_captions_that_do_not_match_are_refused():
    with pytest.raises(ValueError):
        rd.timing([SCENES[1]], rd.cues(SRT), 4)


@pytest.mark.parametrize("length,clips", [(3, 1), (5, 1), (5.1, 2), (9.6, 2), (10.2, 3)])
def test_long_scenes_become_continuing_clips(length, clips):
    frames = rd.split(length)
    assert len(frames) == clips and all(n % 4 == 1 and 25 <= n <= 121 for n in frames)
    assert sum(frames) - (clips - 1) >= length * rd.FPS - rd.FPS  # tpad covers less than one second


def test_bad_motion_text_falls_back(studio):
    plan = rd.make_plan(studio, 3.8, ask=lambda *_: '{"acao": "Zoom in fast"}')
    assert {s["origem_movimento"] for s in plan["cenas"]} == {"padrao"}


def test_motion_text_enters_the_prompt_with_a_still_camera(studio):
    scene = rd.make_plan(studio, 3.8, ask=good)["cenas"][1]
    assert "turns her head" in scene["prompts"][0] and "locked on a tripod" in scene["prompts"][0] and "face stays visible" in scene["prompts"][0]
    assert "Cena 2" in rd.describe(rd.make_plan(studio, 3.8, ask=good))


def test_changed_still_and_oversized_blocks_are_refused(studio):
    plan = rd.make_plan(studio, 3.8, ask=good)
    (studio / "cena_001.png").write_bytes(b"other")
    with pytest.raises(ValueError, match="changed"):
        rd.make_jobs(studio, rd.pick(plan, "1"))
    plan["cenas"][1]["quadros"] = [121] * 6
    plan["cenas"][1]["prompts"] *= 6
    with pytest.raises(ValueError, match="limit"):
        rd.make_jobs(studio, rd.pick(plan, "2"))
    with pytest.raises(ValueError):
        rd.pick(plan, "9")


def test_generation_without_key_blocks(studio, tmp_path, monkeypatch):
    monkeypatch.delenv("KAGGLE_API_TOKEN", raising=False)
    assert rd.generate(studio, rd.make_plan(studio, 3.8, ask=good), tmp_path / "o", "1") == 2


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_block_is_checked_and_assembled_with_the_narration(studio, tmp_path):
    pytest.importorskip("numpy")

    def make(*args):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)

    for number in (1, 2):
        make("-f", "lavfi", "-i", "testsrc=s=1024x576", "-frames:v", 1, studio / f"cena_{number:03}.png")
    make("-f", "lavfi", "-i", "sine=d=3.8", "-f", "lavfi", "-i", "color=s=320x180:d=3.8", "-shortest", studio / "video.mp4")
    plan = rd.make_plan(studio, 3.8, ask=good)
    out = tmp_path / "out"
    out.mkdir()

    def send(jobs, _name, folder, _limit):
        for item in jobs:
            source = "testsrc" if item["id"] == "cena-001-1" else "color=gray"
            make("-f", "lavfi", "-i", f"{source}{'=' if source == 'testsrc' else ':'}s=1280x704:r=24", "-frames:v",
                 item["frames"], "-pix_fmt", "yuv420p", folder / f"{item['id']}.mp4")
        return [item["id"] for item in jobs]

    assert rd.generate(studio, plan, out, "1,2", send=send) == 0
    checks = {row["clipe"]: row for row in json.loads((out / "qualidade.json").read_text())}
    assert checks["cena-002-1"]["problemas"] == ["fosco", "parado"]  # a flat frozen clip is flagged
    assert abs(rd.seconds(out / "previa.mp4") - 4.8) < 0.15
    rd.main(["montar", str(studio), str(_save(plan, tmp_path)), str(out), str(tmp_path / "um.mp4"), "2"])
    assert abs(rd.seconds(tmp_path / "um.mp4") - 3.8) < 0.15


def _save(plan, folder):
    path = folder / "plano.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    return path


def timed(text, start=0.0):
    return [{"palavra": w, "inicio": start + n * .3, "fim": start + n * .3 + .25} for n, w in enumerate(text.split())]


def test_channel_voice_captions_keep_the_script_and_cut_in_the_pauses():
    lines = rd.phrases(timed(SCENES[0]["texto"])) + rd.phrases(timed(SCENES[1]["texto"], 1.5))
    lines = rd.join_captions(lines, 3.0)
    assert rd.cues(rd.to_srt(lines))[0][2] == "O vidro estala."
    first, second = rd.timing(SCENES, rd.cues(rd.to_srt(lines)), 3.0)
    assert 0.85 < first[1] < 1.5 and first[1] == second[0] and second[1] == 3.0


def test_takes_never_split_a_scene():
    scenes = [{"texto": "a" * 300}, {"texto": "b" * 300}, {"texto": "c" * 100}]
    assert [len(g) for g in rd.blocks(scenes)] == [1, 2]


def test_no_word_is_left_alone_on_screen():
    lines = [(0, 1, "Elora caminha até a caixa no canto da"), (1, 2, "sala."), (2, 3, "Ela olha.")]
    assert rd.tidy(lines) == [(0, 2, "Elora caminha até a caixa no canto da sala."), (2, 3, "Ela olha.")]


def test_each_clip_of_a_long_scene_gets_its_own_action():
    scene = SCENES[1]
    move, origin = rd.motion(scene, 3, good)
    assert origin == "ia_local" and len({rd.prompt(scene, move, n) for n in range(3)}) == 3
    repeated = json.dumps(MOVE | {"acoes": ["She slowly turns her head."] * 3})
    assert rd.motion(scene, 3, lambda *_: repeated)[1] == "padrao"


def test_founder_corrections_change_the_text_and_the_still(studio, tmp_path):
    board = json.loads((studio / "storyboard.json").read_text())
    board["cenas"][0]["texto"] = "Elora olha. Eloraz não."
    (studio / "storyboard.json").write_text(json.dumps(board))
    fixes = tmp_path / "imagens"
    fixes.mkdir()
    (fixes / "cena_002.png").write_bytes(b"new")
    rd.adjust(studio, {"Elora": "Laura"}, fixes)
    assert json.loads((studio / "storyboard.json").read_text())["cenas"][0]["texto"] == "Laura olha. Eloraz não."
    assert (studio / "cena_002.png").read_bytes() == b"new"


def test_a_correction_made_after_the_plan_is_accepted(studio, tmp_path):
    plan = rd.make_plan(studio, 3.8, ask=good)
    fixes = tmp_path / "imagens"
    fixes.mkdir()
    (fixes / "cena_001.png").write_bytes(b"new")
    rd.adjust(studio, {}, fixes)
    assert rd.make_jobs(studio, rd.pick(plan, "1"))[0]["image_sha256"] != plan["cenas"][0]["imagem_sha256"]
