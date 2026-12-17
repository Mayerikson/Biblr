import json

from vbp.cli import main


def test_visual_bible_continuity_audit_cli_writes_report(tmp_path):
    bible = {
        "schema_version": "biblr.visual_bible.v1",
        "episode_id": "DSS001",
        "version": "1.0.0",
        "scenes": [
            {"scene_id": 1, "continuity": {
                "characters": [{"entity_id": "SCRIBE", "provenance": "INFERRED",
                                "description": "Escriba com túnica clara.",
                                "inference_basis": "Reconstrução ilustrativa."}],
                "locations": [], "artifacts": []}},
            {"scene_id": 2, "continuity": {
                "characters": [{"entity_id": "SCRIBE", "provenance": "INFERRED",
                                "description": "Escriba com túnica escura.",
                                "inference_basis": "Reconstrução ilustrativa."}],
                "locations": [], "artifacts": []}},
        ],
    }
    source = tmp_path / "visual-bible.json"
    output = tmp_path / "continuity-report.json"
    source.write_text(json.dumps(bible), encoding="utf-8")

    code = main([
        "visual-bible", "audit-continuity",
        "--input", str(source),
        "--output", str(output),
    ])

    assert code == 1
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["status"] == "REVIEW_REQUIRED"
    assert report["visual_inspection_performed"] is False
