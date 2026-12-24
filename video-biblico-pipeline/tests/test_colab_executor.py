"""Offline regression tests for the Colab orchestrator."""

import hashlib
import json
import subprocess
import zipfile

import pytest

from scripts import colab_execute as executor
from vbp.colab_bridge import build_request


@pytest.fixture
def context(tmp_path):
    root = tmp_path / "drive"
    models = tmp_path / "local_models"

    (root / "checkpoints").mkdir(parents=True)

    entries = []

    for name in sorted(executor.EXPECTED_FILES):
        path = root / "models" / name
        path.parent.mkdir(parents=True, exist_ok=True)

        content = name.encode("utf-8")
        path.write_bytes(content)

        entries.append({
            "file": name,
            "bytes": len(content),
            "sha256": hashlib.sha256(content).hexdigest(),
        })

    manifest = {
        "schema_version": "1.0",
        "status": "VERIFIED_LOCAL_CACHE",
        "models": executor.EXPECTED_MODELS,
        "files": entries,
        "total_bytes": sum(e["bytes"] for e in entries),
        "production_authorized": False,
    }

    executor.write_json(
        root / "checkpoints/model-cache-manifest.json",
        manifest,
    )

    request = build_request(
        "EXECUTOR-001",
        "Neutral cinematic test scene",
    )

    request_path = tmp_path / "request.json"

    executor.write_json(request_path, request)

    return root, models, request, request_path


def mock_execution(monkeypatch, fail=None):
    calls = []

    def worker(module, arguments, timeout):
        calls.append(module)

        if module == fail:
            raise subprocess.TimeoutExpired(
                module, timeout
            )

        if module.endswith("colab_t5_worker"):
            arguments[1].write_bytes(b"embeddings")
            return

        request = executor.read_json(arguments[0])
        work = arguments[2]
        request_id = request["request_id"]

        video = work / f"{request_id}.mp4"
        video.write_bytes(b"synthetic-video")

        report = {
            **request,
            "status": "COMPLETED",
            "sha256": hashlib.sha256(
                video.read_bytes()
            ).hexdigest(),
            "bytes": video.stat().st_size,
        }

        executor.write_json(
            work / f"{request_id}.json",
            report,
        )

    def validate(request, report, video):
        digest = hashlib.sha256(
            video.read_bytes()
        ).hexdigest()

        if digest != report["sha256"]:
            raise ValueError("Video hash mismatch")

        return {
            "video_sha256": digest,
            "technical_status": "TECHNICAL_PASS",
        }

    monkeypatch.setattr(executor, "run_worker", worker)
    monkeypatch.setattr(
        executor, "validate_local_video", validate
    )
    monkeypatch.setattr(
        executor.shutil, "which", lambda name: name
    )

    return calls


def test_restore_models(context):
    root, models, _, _ = context

    executor.restore_models(root, models)

    for name in executor.EXPECTED_FILES:
        assert (models / name).read_bytes() == (
            root / "models" / name
        ).read_bytes()


def test_reuse_existing_cache(context):
    root, models, _, _ = context

    executor.restore_models(root, models)

    for name in executor.EXPECTED_FILES:
        (root / "models" / name).unlink()

    executor.restore_models(root, models)


def test_corrupted_source_rejected(context):
    root, models, _, _ = context

    name = sorted(executor.EXPECTED_FILES)[0]

    (root / "models" / name).write_bytes(b"corrupted")

    with pytest.raises(ValueError):
        executor.restore_models(root, models)


def test_corrupted_local_cache_rejected(context):
    root, models, _, _ = context

    executor.restore_models(root, models)

    name = sorted(executor.EXPECTED_FILES)[0]

    (models / name).write_bytes(b"corrupted")

    with pytest.raises(ValueError):
        executor.restore_models(root, models)


def test_manifest_path_traversal_rejected(context):
    root, models, _, _ = context

    path = root / "checkpoints/model-cache-manifest.json"

    manifest = executor.read_json(path)
    manifest["files"][0]["file"] = "../unexpected"

    path.write_text(
        json.dumps(manifest),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        executor.restore_models(root, models)


def test_complete_execution(context, monkeypatch):
    root, models, request, request_path = context

    calls = mock_execution(monkeypatch)

    package = executor.execute(
        request_path, root, models
    )

    assert package.is_file()

    assert calls == [
        "scripts.colab_t5_worker",
        "scripts.colab_ltx_worker",
    ]

    request_id = request["request_id"]

    with zipfile.ZipFile(package) as archive:
        assert set(archive.namelist()) == {
            f"{request_id}.mp4",
            f"{request_id}.json",
        }

        report = json.loads(
            archive.read(f"{request_id}.json")
        )

        assert report["production_authorized"] is False
        assert report["publication_eligible"] is False

    completed = executor.read_json(
        root / "checkpoints" /
        f"{request_id}.completed.json"
    )

    assert completed["status"] == "COMPLETED"
    assert completed["technical_status"] == "TECHNICAL_PASS"


def test_duplicate_execution_blocked(
    context, monkeypatch
):
    root, models, _, request_path = context

    calls = mock_execution(monkeypatch)

    executor.execute(request_path, root, models)

    with pytest.raises(FileExistsError):
        executor.execute(request_path, root, models)

    assert len(calls) == 2


@pytest.mark.parametrize(
    "module,phase,expected_calls",
    [
        (
            "scripts.colab_t5_worker",
            "T5_ENCODING",
            1,
        ),
        (
            "scripts.colab_ltx_worker",
            "LTX_GENERATION",
            2,
        ),
    ],
)
def test_worker_failure_no_retry(
    context,
    monkeypatch,
    module,
    phase,
    expected_calls,
):
    root, models, request, request_path = context

    calls = mock_execution(
        monkeypatch, fail=module
    )

    with pytest.raises(subprocess.TimeoutExpired):
        executor.execute(request_path, root, models)

    request_id = request["request_id"]

    failure = executor.read_json(
        root / "checkpoints" /
        f"{request_id}.failed.json"
    )

    assert failure["status"] == "FAILED"
    assert failure["phase"] == phase
    assert failure["automatic_retry"] is False

    assert not (
        root / "returns" /
        f"{request_id}-RETURN.zip"
    ).exists()

    with pytest.raises(FileExistsError):
        executor.execute(request_path, root, models)

    assert len(calls) == expected_calls


def test_invalid_request_never_executes(
    context, monkeypatch
):
    root, models, request, request_path = context

    calls = mock_execution(monkeypatch)

    request["production_authorized"] = True

    request_path.write_text(
        json.dumps(request),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        executor.execute(request_path, root, models)

    assert calls == []


def test_missing_ffmpeg_blocks_execution(
    context, monkeypatch
):
    root, models, _, request_path = context

    calls = mock_execution(monkeypatch)

    monkeypatch.setattr(
        executor.shutil, "which", lambda name: None
    )

    with pytest.raises(RuntimeError):
        executor.execute(request_path, root, models)

    assert calls == []


def test_worker_offline_environment(monkeypatch):
    captured = {}

    def run(command, **kwargs):
        captured["command"] = command
        captured.update(kwargs)

    monkeypatch.setattr(
        executor.subprocess, "run", run
    )

    executor.run_worker(
        "scripts.colab_t5_worker",
        ["request.json", "embeddings", "models"],
        timeout=600,
    )

    assert captured["env"]["HF_HUB_OFFLINE"] == "1"
    assert captured["env"]["TRANSFORMERS_OFFLINE"] == "1"
    assert captured["timeout"] == 600
    assert captured["check"] is True
@pytest.fixture
def i2v_context(context):
    from PIL import Image
    from vbp.colab_bridge import build_i2v_request

    root, models, _, request_path = context

    reference = (
        request_path.parent
        / "EXECUTOR-I2V-reference.png"
    )

    Image.new(
        "RGB",
        (768, 448),
        (40, 80, 120),
    ).save(reference)

    request = build_i2v_request(
        "EXECUTOR-I2V",
        "Slow cinematic camera movement",
        reference,
    )

    request_path.write_text(
        json.dumps(request),
        encoding="utf-8",
    )

    return root, models, request, request_path, reference


def test_i2v_complete_execution(
    i2v_context,
    monkeypatch,
):
    from vbp.colab_bridge import validate_reference_image

    root, models, request, request_path, reference = (
        i2v_context
    )

    calls = mock_execution(monkeypatch)

    original_worker = executor.run_worker
    staged = []

    def worker(module, arguments, timeout):
        local_request = arguments[0]

        local_reference = (
            local_request.parent
            / request["reference_image"]["file"]
        )

        validate_reference_image(
            request,
            local_reference,
        )

        assert local_reference != reference

        assert local_reference.read_bytes() == (
            reference.read_bytes()
        )

        staged.append(module)

        return original_worker(
            module,
            arguments,
            timeout,
        )

    monkeypatch.setattr(
        executor,
        "run_worker",
        worker,
    )

    package = executor.execute(
        request_path,
        root,
        models,
    )

    assert package.is_file()

    assert calls == staged == [
        "scripts.colab_t5_worker",
        "scripts.colab_ltx_worker",
    ]

    with zipfile.ZipFile(package) as archive:
        report = json.loads(
            archive.read("EXECUTOR-I2V.json")
        )

    assert report["operation"] == "image_to_video"

    assert report["reference_image"] == (
        request["reference_image"]
    )

    assert report["conditioning"] == (
        request["conditioning"]
    )

    assert report["production_authorized"] is False
    assert report["publication_eligible"] is False


@pytest.mark.parametrize(
    "failure",
    ["missing", "corrupted"],
)
def test_i2v_invalid_reference_blocks_execution(
    i2v_context,
    monkeypatch,
    failure,
):
    root, models, request, request_path, reference = (
        i2v_context
    )

    calls = mock_execution(monkeypatch)

    if failure == "missing":
        reference.unlink()
    else:
        reference.write_bytes(b"corrupted image")

    with pytest.raises(ValueError):
        executor.execute(
            request_path,
            root,
            models,
        )

    assert calls == []

    assert not models.exists()

    assert not (
        root / "checkpoints"
        / "EXECUTOR-I2V.started.json"
    ).exists()


def test_i2v_corrupted_staging_blocks_workers(
    i2v_context,
    monkeypatch,
):
    root, models, request, request_path, reference = (
        i2v_context
    )

    calls = mock_execution(monkeypatch)

    original_copy = executor.copy_exclusive

    def corrupt_copy(source, destination):
        original_copy(source, destination)

        if destination.name == reference.name:
            destination.write_bytes(b"corrupted staging")

    monkeypatch.setattr(
        executor,
        "copy_exclusive",
        corrupt_copy,
    )

    with pytest.raises(ValueError):
        executor.execute(
            request_path,
            root,
            models,
        )

    assert calls == []

    failure = executor.read_json(
        root / "checkpoints"
        / "EXECUTOR-I2V.failed.json"
    )

    assert failure["phase"] == "REFERENCE_STAGING"
    assert failure["automatic_retry"] is False

    assert not (
        root / "returns"
        / "EXECUTOR-I2V-RETURN.zip"
    ).exists()
