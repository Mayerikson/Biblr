import json
import subprocess
from pathlib import Path

import pytest

from scripts import collect_local_baseline as baseline


def test_sanitize_env_removes_credentials_without_logging_values():
    clean, removed = baseline._sanitize_env({
        "PATH": "safe-path",
        "OPENROUTER_API_KEY": "secret-value",
        "GITHUB_TOKEN": "secret-token",
        "NORMAL_SETTING": "value",
    })
    assert clean["PATH"] == "safe-path"
    assert clean["NORMAL_SETTING"] == "value"
    assert "OPENROUTER_API_KEY" not in clean
    assert "GITHUB_TOKEN" not in clean
    assert "secret-value" not in json.dumps(clean)
    assert removed == 2


def test_pytest_summary_parser_extracts_counts():
    result = baseline._pytest_counts("943 passed, 2 skipped, 1 warning in 20.1s")
    assert result == {"passed": 943, "skipped": 2, "warnings": 1}


def test_doctor_acceptance_ignores_optional_provider_keys_but_requires_local_tools():
    stdout = json.dumps([
        {"item": "python>=3.11", "status": "PASS"},
        {"item": "ffmpeg", "status": "PASS"},
        {"item": "ffprobe", "status": "PASS"},
        {"item": "renderer selecionado", "status": "PASS"},
        {"item": "LLM provider key", "status": "FAIL"},
    ])
    report = baseline._doctor_acceptance(stdout)
    assert report["status"] == "PASS"
    assert report["required"]["ffmpeg"] == "PASS"
    assert report["non_required_checks"][0]["status"] == "FAIL"


def test_doctor_acceptance_fails_when_ffprobe_missing():
    stdout = json.dumps([
        {"item": "python>=3.11", "status": "PASS"},
        {"item": "ffmpeg", "status": "PASS"},
        {"item": "ffprobe", "status": "FAIL"},
        {"item": "renderer selecionado", "status": "PASS"},
    ])
    assert baseline._doctor_acceptance(stdout)["status"] == "FAIL"


def test_snapshot_copies_tracked_working_tree_but_excludes_local_secrets(tmp_path):
    repo = tmp_path / "repo"
    project = repo / "video-biblico-pipeline"
    project.mkdir(parents=True)
    (project / "scripts").mkdir()
    (project / "config").mkdir()
    (project / "tests").mkdir()
    (project / "scripts" / "vbp.py").write_text("print('working tree')", encoding="utf-8")
    (project / "config" / "pipeline.example.toml").write_text("example=true", encoding="utf-8")
    (project / "config" / "pipeline.toml").write_text("secret_config=true", encoding="utf-8")
    (project / ".env").write_text("API_KEY=secret", encoding="utf-8")
    (project / "tests" / "test_one.py").write_text("def test_ok(): pass", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "add", "video-biblico-pipeline"], cwd=repo, check=True)

    destination = tmp_path / "snapshot"
    destination.mkdir()
    copied = baseline._copy_tracked_snapshot(project, destination)

    assert copied["copied_files"] == 3
    assert (destination / "scripts" / "vbp.py").read_text(encoding="utf-8") == "print('working tree')"
    assert (destination / "config" / "pipeline.example.toml").is_file()
    assert (destination / "tests" / "test_one.py").is_file()
    assert not (destination / ".env").exists()
    assert not (destination / "config" / "pipeline.toml").exists()


def test_safe_output_rejects_absolute_and_parent_escape_paths(tmp_path):
    with pytest.raises(ValueError, match="relativo"):
        baseline._safe_output(tmp_path, str(tmp_path / "report.json"))
    with pytest.raises(ValueError, match="não pode sair"):
        baseline._safe_output(tmp_path, "../../outside.json")


def test_demo_validation_rejects_missing_demo_runs(tmp_path):
    report = baseline._validate_demo(tmp_path, {}, 30)
    assert report["status"] == "FAIL"



def test_progress_bar_is_cmd_compatible_and_contains_percent_and_elapsed(monkeypatch, capsys):
    monkeypatch.setattr(baseline.sys.stdout, "isatty", lambda: False)
    baseline._render_progress("Testes completos", 42.5, "10/20 testes", baseline.time.monotonic())
    output = capsys.readouterr().out
    assert "42.5%" in output
    assert "Testes completos" in output
    assert "10/20 testes" in output
    assert "00:00" in output


def test_run_reports_live_progress_and_captures_output(tmp_path):
    import sys

    updates = []
    result = baseline._run(
        "smoke",
        [sys.executable, "-c", "print('collected 2 items'); print('test_one PASSED'); print('test_two PASSED')"],
        tmp_path,
        dict(__import__("os").environ),
        30,
        progress=lambda percent, detail: updates.append((percent, detail)),
        progress_range=(10, 50),
    )
    assert result["status"] == "PASS"
    assert result["stdout_tail"]
    assert any("1/2 testes" in detail for _, detail in updates)
    assert updates[-1][0] == 50
