import json
from argparse import Namespace
from pathlib import Path

import pytest

from vbp.cli import cmd_editorial
from vbp.editorial_evaluation import CONTRACT_VERSION, CRITERIA


def _document(gate_status="CLEAR"):
    return {
        "schema_version": CONTRACT_VERSION,
        "episode_id": "DSS001",
        "editorial_profile_id": "biblr-biblical",
        "segments": [{
            "segment_id": "S001",
            "excerpt": "Trecho sintético para teste do comando.",
            "assessments": [
                {
                    "criterion": criterion,
                    "score": 4,
                    "method": "RULE",
                    "rationale": f"Justificativa {criterion}.",
                    "evidence": "Trecho sintético S001.",
                }
                for criterion in CRITERIA
            ],
            "gates": {
                gate: {
                    "status": gate_status if gate == "factual" else "CLEAR",
                    "rationale": f"Estado de teste: {gate}.",
                }
                for gate in ("factual", "ethics", "rights")
            },
        }],
    }


def _args(source: Path, output=None, overwrite=False):
    return Namespace(input=source, output=output, overwrite=overwrite)


def test_editorial_cli_writes_report_without_overwriting_input(tmp_path, capsys):
    source = tmp_path / "evaluation.json"
    output = tmp_path / "reports" / "DSS001-editorial.json"
    original = json.dumps(_document(), ensure_ascii=False)
    source.write_text(original, encoding="utf-8")

    assert cmd_editorial(_args(source, output)) == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["status"] == "HUMAN_REVIEW_REQUIRED"
    assert report["release_eligible"] is False
    assert report["report_path"] == str(output.resolve())
    assert source.read_text(encoding="utf-8") == original
    assert json.loads(capsys.readouterr().out)["human_review_required"] is True


def test_editorial_cli_returns_nonzero_for_blocked_gate(tmp_path, capsys):
    source = tmp_path / "blocked.json"
    source.write_text(json.dumps(_document("FLAGGED")), encoding="utf-8")

    assert cmd_editorial(_args(source)) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "BLOCKED"


def test_editorial_cli_refuses_to_overwrite_existing_report(tmp_path):
    source = tmp_path / "evaluation.json"
    output = tmp_path / "report.json"
    source.write_text(json.dumps(_document()), encoding="utf-8")
    output.write_text("preserve-me", encoding="utf-8")

    with pytest.raises(FileExistsError, match="--overwrite"):
        cmd_editorial(_args(source, output))
    assert output.read_text(encoding="utf-8") == "preserve-me"


def test_editorial_cli_never_allows_report_to_replace_input(tmp_path):
    source = tmp_path / "evaluation.json"
    source.write_text(json.dumps(_document()), encoding="utf-8")

    with pytest.raises(ValueError, match="não pode substituir"):
        cmd_editorial(_args(source, source, overwrite=True))


def test_editorial_cli_reports_missing_storyboard_scene(tmp_path, capsys):
    source = tmp_path / "evaluation.json"
    storyboard = tmp_path / "storyboard.json"
    payload = _document()
    payload["segments"][0]["scene_id"] = 1
    source.write_text(json.dumps(payload), encoding="utf-8")
    storyboard.write_text(
        json.dumps({"cenas": [{"id": 1}, {"id": 2}]}),
        encoding="utf-8",
    )
    args = _args(source)
    args.storyboard = storyboard

    assert cmd_editorial(args) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "INCOMPLETE"
    assert report["storyboard_coverage"]["missing_scene_ids"] == [2]


def test_editorial_cli_requires_scene_mapping_when_storyboard_is_supplied(tmp_path, capsys):
    source = tmp_path / "evaluation.json"
    storyboard = tmp_path / "storyboard.json"
    source.write_text(json.dumps(_document()), encoding="utf-8")
    storyboard.write_text(json.dumps({"cenas": [{"id": 1}]}), encoding="utf-8")
    args = _args(source)
    args.storyboard = storyboard

    assert cmd_editorial(args) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "INCOMPLETE"
    assert report["storyboard_coverage"]["unmapped_segment_ids"] == ["S001"]
