"""The 60-120 s pilot draft must fit the engine before spending any GPU."""

import json
from pathlib import Path

from vbp.audiovisual_feasibility import NARRATIVE_TECHNIQUES
from vbp.colab_bridge import build_request
from vbp.storyboard import build_storyboard, direct_storyboard

PILOT = Path(__file__).resolve().parents[1] / "data/pilots/cinematic-pilot-001.json"


def test_pilot_fits_duration_clip_limit_and_direction(cfg):
    pilot = json.loads(PILOT.read_text(encoding="utf-8"))
    cfg["video"].update(pilot["video"])
    board, _ = build_storyboard(pilot["script"], cfg)
    specs = {scene["id"]: scene for scene in pilot["scenes"]}
    assert set(specs) == {scene["id"] for scene in board["cenas"]}
    assert all(s["narrative_profile"] in NARRATIVE_TECHNIQUES
               for s in specs.values())

    directed = direct_storyboard(
        board, {i: s["cinematic_direction"] for i, s in specs.items()},
    )
    assert all("DIRECAO CINEMATOGRAFICA" in scene["prompt_imagem"]
               for scene in directed["cenas"])

    contract = build_request("probe", "probe")
    clip = contract["frames"] / contract["fps"]
    seconds = [len(scene["texto"].split()) / pilot["video"]["palavras_por_minuto"]
               * 60 for scene in board["cenas"]]
    assert 60 <= sum(seconds) <= 120
    assert max(seconds) <= clip
    assert len({scene["texto"] for scene in board["cenas"]}) == len(seconds)
    assert pilot["production_authorized"] is False
    assert pilot["publication_eligible"] is False
