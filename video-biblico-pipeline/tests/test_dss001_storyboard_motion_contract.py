import json
from pathlib import Path

from vbp.art_review import review_storyboard
from vbp.storyboard import SHOT_MOTION, SUPPORTED_MOTIONS


ROOT = Path(__file__).resolve().parents[1]
DSS001_STORYBOARD = ROOT / "docs" / "episodes" / "DSS001" / "storyboard.json"


def test_dss001_all_27_scenes_use_supported_camera_contract():
    board = json.loads(DSS001_STORYBOARD.read_text(encoding="utf-8"))
    scenes = board["cenas"]

    assert len(scenes) == 27
    assert [scene["id"] for scene in scenes] == list(range(1, 28))
    assert all(scene["plano"] in SHOT_MOTION for scene in scenes)
    assert all(scene["movimento"] in SUPPORTED_MOTIONS for scene in scenes)


def test_dss001_art_review_does_not_misclassify_valid_motion_as_missing():
    board = json.loads(DSS001_STORYBOARD.read_text(encoding="utf-8"))
    findings = review_storyboard(board)

    incomplete = [item for item in findings if item["criterio"] == "cena_incompleta"]
    assert incomplete == []
