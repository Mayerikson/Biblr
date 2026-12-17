import json
from argparse import Namespace
from pathlib import Path

import pytest

from vbp.cli import cmd_visual_bible
from vbp.visual_bible import REQUIRED_CHECKS, SCHEMA_VERSION


def _bible():
    return {
        "schema_version": SCHEMA_VERSION,
        "episode_id": "DSS001",
        "version": "1.0.0",
        "visual_identity": {
            "medium": "documentário híbrido",
            "palette": "ocre e grafite",
            "lighting": "luz natural",
            "texture": "textura documental",
            "aspect_ratio": "16:9",
            "style_reference": "referência pendente de aprovação",
        },
        "visual_identity_provenance": {
            key: {
                "provenance": "INFERRED",
                "description": f"Atributo {key} de fixture.",
                "inference_basis": "Fixture sintético para teste de CLI.",
            }
            for key in ("medium", "palette", "lighting", "texture", "aspect_ratio", "style_reference")
        },
        "scenes": [{
            "scene_id": 1,
            "narrative_function": "Situar a região.",
            "visual_category": "paisagem_historica",
            "composition": {"shot": "wide", "movement": "pan_right"},
            "continuity": {"characters": [], "locations": [], "artifacts": []},
            "references": [{
                "reference_id": "REF-CLI",
                "source": "https://archive.example.org/fixture",
                "role": "fonte sintética de referência",
                "description": "Referência sintética para validar o contrato do CLI.",
                "provenance": "OBSERVED",
                "evidence_ref": "source:fixture:REF-CLI",
                "license_status": "CLEAR",
                "license_evidence_ref": "license:fixture:REF-CLI",
            }],
            "checks": [
                {
                    "check_id": name,
                    "status": "PASS",
                    "rationale": f"Fixture {name}.",
                    "evidence": f"Evidência sintética {name}.",
                    "reference_ids": ["REF-CLI"] if name in {"historical_accuracy", "rights"} else [],
                }
                for name in REQUIRED_CHECKS
            ],
        }],
    }


def _args(source: Path, storyboard=None, output=None, overwrite=False):
    return Namespace(input=source, storyboard=storyboard, output=output, overwrite=overwrite)


def test_visual_bible_cli_writes_report_and_preserves_input(tmp_path, capsys):
    source = tmp_path / "bible.json"
    output = tmp_path / "reports" / "report.json"
    original = json.dumps(_bible(), ensure_ascii=False)
    source.write_text(original, encoding="utf-8")

    assert cmd_visual_bible(_args(source, output=output)) == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["status"] == "PASS"
    assert report["publication_eligible"] is False
    assert report["report_path"] == str(output.resolve())
    assert source.read_text(encoding="utf-8") == original
    assert json.loads(capsys.readouterr().out)["automatic_correction_allowed"] is False


def test_visual_bible_cli_detects_missing_storyboard_scene(tmp_path, capsys):
    source = tmp_path / "bible.json"
    storyboard = tmp_path / "storyboard.json"
    source.write_text(json.dumps(_bible()), encoding="utf-8")
    storyboard.write_text(json.dumps({"cenas": [{"id": 1}, {"id": 2}]}), encoding="utf-8")

    assert cmd_visual_bible(_args(source, storyboard=storyboard)) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "NOT_ASSESSED"
    assert report["storyboard_coverage"]["missing_scene_ids"] == [2]


def test_visual_bible_cli_refuses_to_overwrite_existing_report(tmp_path):
    source = tmp_path / "bible.json"
    output = tmp_path / "report.json"
    source.write_text(json.dumps(_bible()), encoding="utf-8")
    output.write_text("preserve-me", encoding="utf-8")

    with pytest.raises(FileExistsError, match="--overwrite"):
        cmd_visual_bible(_args(source, output=output))
    assert output.read_text(encoding="utf-8") == "preserve-me"


def test_visual_bible_cli_refuses_to_replace_input(tmp_path):
    source = tmp_path / "bible.json"
    source.write_text(json.dumps(_bible()), encoding="utf-8")

    with pytest.raises(ValueError, match="não pode substituir"):
        cmd_visual_bible(_args(source, output=source, overwrite=True))
