import json
from pathlib import Path

from vbp.visual_bible import evaluate_visual_bible


ROOT = Path(__file__).resolve().parents[1]
EPISODE = ROOT / "docs" / "episodes" / "DSS001"


def test_dss001_visual_bible_covers_exact_27_scene_storyboard():
    bible = json.loads((EPISODE / "visual-bible.v1.json").read_text(encoding="utf-8"))
    storyboard = json.loads((EPISODE / "storyboard.json").read_text(encoding="utf-8"))
    scene_ids = [scene["id"] for scene in storyboard["cenas"]]

    report = evaluate_visual_bible(bible, storyboard_scene_ids=scene_ids)

    assert report["scene_count"] == 27
    assert report["storyboard_coverage"]["complete"] is True
    assert report["storyboard_coverage"]["missing_scene_ids"] == []
    assert report["storyboard_coverage"]["extra_scene_ids"] == []
    assert report["automatic_correction_allowed"] is False
    assert report["publication_eligible"] is False


def test_dss001_does_not_claim_visual_continuity_or_rights_without_assets():
    bible = json.loads((EPISODE / "visual-bible.v1.json").read_text(encoding="utf-8"))
    storyboard = json.loads((EPISODE / "storyboard.json").read_text(encoding="utf-8"))
    report = evaluate_visual_bible(bible, storyboard_scene_ids=[scene["id"] for scene in storyboard["cenas"]])

    assert report["status"] == "NOT_ASSESSED"
    assert all(scene["references"] == [] for scene in report["scenes"])
    assert all(
        scene["quality_gate"] == "NOT_ASSESSED"
        for scene in report["scenes"]
    )
    assert all(
        next(check for check in scene["checks"] if check["check_id"] == "rights")["status"] == "NOT_ASSESSED"
        for scene in report["scenes"]
    )


def test_dss001_scene_composition_metadata_is_complete_but_not_visual_approval():
    bible = json.loads((EPISODE / "visual-bible.v1.json").read_text(encoding="utf-8"))
    storyboard = json.loads((EPISODE / "storyboard.json").read_text(encoding="utf-8"))
    report = evaluate_visual_bible(bible, storyboard_scene_ids=[scene["id"] for scene in storyboard["cenas"]])

    assert all(
        next(check for check in scene["checks"] if check["check_id"] == "scene_composition")["status"] == "PASS"
        for scene in report["scenes"]
    )
    assert all(scene["automatic_correction_allowed"] is False for scene in report["scenes"])
