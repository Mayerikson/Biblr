"""Reusable experimental Biblr-Colab execution orchestrator."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

from pathlib import Path, PurePosixPath

from vbp.colab_bridge import (
    validate_request,
    validate_reference_image,
)
from vbp.colab_probe import validate_local_video


EXPECTED_MODELS = {
    "ltx": {
        "repository": "Lightricks/LTX-Video",
        "revision": "8984fa25007f376c1a299016d0957a37a2f797bb",
    },
    "t5": {
        "repository": "PixArt-alpha/PixArt-XL-2-1024-MS",
        "revision": "b89adadeccd9ead2adcb9fa2825d3fabec48d404",
    },
}

EXPECTED_FILES = {
    "ltx/ltxv-2b-0.9.8-distilled.safetensors",
    "t5/text_encoder/config.json",
    "t5/text_encoder/model-00001-of-00002.safetensors",
    "t5/text_encoder/model-00002-of-00002.safetensors",
    "t5/text_encoder/model.safetensors.index.json",
    "t5/tokenizer/added_tokens.json",
    "t5/tokenizer/special_tokens_map.json",
    "t5/tokenizer/spiece.model",
    "t5/tokenizer/tokenizer_config.json",
}


def read_json(path):
    return json.loads(
        Path(path).read_text(encoding="utf-8")
    )


def write_json(path, payload):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(
            payload,
            stream,
            indent=2,
            ensure_ascii=False,
        )


def model_sha256(path):
    digest = hashlib.sha256()

    with Path(path).open("rb") as stream:
        for chunk in iter(
            lambda: stream.read(8 * 1024**2), b""
        ):
            digest.update(chunk)

    return digest.hexdigest()


def verify_model(path, entry):
    path = Path(path)

    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Invalid model file: {path}")

    if path.stat().st_size != entry["bytes"]:
        raise ValueError(f"Model size mismatch: {path}")

    if model_sha256(path) != entry["sha256"]:
        raise ValueError(f"Model hash mismatch: {path}")


def restore_models(root, model_root):
    root = Path(root)
    model_root = Path(model_root)

    manifest = read_json(
        root / "checkpoints/model-cache-manifest.json"
    )

    if (
        manifest.get("schema_version") != "1.0"
        or manifest.get("status") != "VERIFIED_LOCAL_CACHE"
        or manifest.get("models") != EXPECTED_MODELS
        or manifest.get("production_authorized") is not False
    ):
        raise ValueError("Invalid model cache manifest")

    entries = manifest["files"]
    names = [entry["file"] for entry in entries]

    if (
        len(names) != len(EXPECTED_FILES)
        or set(names) != EXPECTED_FILES
    ):
        raise ValueError("Unexpected model inventory")

    if sum(e["bytes"] for e in entries) != manifest["total_bytes"]:
        raise ValueError("Model inventory size mismatch")

    model_root.mkdir(parents=True, exist_ok=True)

    for entry in entries:
        relative = PurePosixPath(entry["file"])

        source = root / "models" / relative
        target = model_root / relative

        target.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if target.exists():
            verify_model(target, entry)

        else:
            verify_model(source, entry)

            if shutil.disk_usage(
                target.parent
            ).free < entry["bytes"]:
                raise RuntimeError("Insufficient disk space")

            temporary = target.with_name(
                target.name + ".partial"
            )

            with source.open("rb") as reader:
                with temporary.open("xb") as writer:
                    shutil.copyfileobj(
                        reader,
                        writer,
                        length=8 * 1024**2,
                    )

            verify_model(temporary, entry)

            temporary.rename(target)

        print(
            "MODEL_VERIFIED:",
            relative,
            flush=True,
        )

    print("BIBLR_MODEL_RESTORE_PASS", flush=True)


def run_worker(module, arguments, timeout):
    env = os.environ.copy()

    env["PYTORCH_CUDA_ALLOC_CONF"] = (
        "expandable_segments:True"
    )

    env["HF_HUB_OFFLINE"] = "1"
    env["TRANSFORMERS_OFFLINE"] = "1"
    env["HF_HUB_DISABLE_TELEMETRY"] = "1"

    subprocess.run(
        [
            sys.executable,
            "-u",
            "-m",
            module,
            *map(str, arguments),
        ],
        env=env,
        check=True,
        timeout=timeout,
    )


def copy_exclusive(source, destination):
    with Path(source).open("rb") as reader:
        with Path(destination).open("xb") as writer:
            shutil.copyfileobj(reader, writer)


def execute(request_path, root, model_root):
    request = validate_request(
        read_json(request_path)
    )

    root = Path(root).resolve()
    model_root = Path(model_root).resolve()

    request_id = request["request_id"]

    reference = None

    if request["operation"] == "image_to_video":
        reference = (
            Path(request_path).parent
            / request["reference_image"]["file"]
        )

        validate_reference_image(
            request,
            reference,
        )

    for directory in (
        "checkpoints",
        "outputs",
        "reports",
        "returns",
    ):
        (root / directory).mkdir(
            parents=True,
            exist_ok=True,
        )

    claim = root / "checkpoints" / (
        request_id + ".started.json"
    )

    completed = root / "checkpoints" / (
        request_id + ".completed.json"
    )

    failed = root / "checkpoints" / (
        request_id + ".failed.json"
    )

    video = root / "outputs" / (
        request_id + ".mp4"
    )

    report = root / "reports" / (
        request_id + ".json"
    )

    package = root / "returns" / (
        request_id + "-RETURN.zip"
    )

    for path in (
        claim,
        completed,
        failed,
        video,
        report,
        package,
    ):
        if path.exists():
            raise FileExistsError(
                f"Execution already registered: {path}"
            )

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError(f"Missing tool: {tool}")

    identity = {
        "request_id": request_id,
        "request_sha256": request["request_sha256"],
        "automatic_retry": False,
        "production_authorized": False,
        "publication_eligible": False,
    }

    write_json(
        claim,
        {**identity, "status": "STARTED"},
    )

    started = time.monotonic()
    phase = "MODEL_RESTORE"

    try:
        restore_models(root, model_root)

        with tempfile.TemporaryDirectory(
            prefix=f"biblr-{request_id}-"
        ) as directory:
            work = Path(directory)

            local_request = work / "request.json"
            embeddings = work / "embeddings.safetensors"

            write_json(local_request, request)

            if reference is not None:
                phase = "REFERENCE_STAGING"

                local_reference = (
                    work / request["reference_image"]["file"]
                )

                copy_exclusive(
                    reference,
                    local_reference,
                )

                validate_reference_image(
                    request,
                    local_reference,
                )

                print(
                    "BIBLR_REFERENCE_STAGING_PASS",
                    flush=True,
                )

            phase = "T5_ENCODING"

            print("BIBLR_T5_STARTED", flush=True)

            run_worker(
                "scripts.colab_t5_worker",
                [
                    local_request,
                    embeddings,
                    model_root,
                ],
                timeout=600,
            )

            if not embeddings.is_file():
                raise RuntimeError("Missing embeddings")

            phase = "LTX_GENERATION"

            print("BIBLR_LTX_STARTED", flush=True)

            run_worker(
                "scripts.colab_ltx_worker",
                [
                    local_request,
                    embeddings,
                    work,
                    model_root,
                ],
                timeout=900,
            )

            phase = "TECHNICAL_VALIDATION"

            local_video = work / video.name
            local_report = work / report.name

            result = read_json(local_report)

            validation = validate_local_video(
                request,
                result,
                local_video,
            )

            result["orchestration_seconds"] = round(
                time.monotonic() - started, 2
            )

            phase = "RETURN_PACKAGE"

            local_package = work / package.name

            final_report = work / "final-report.json"

            write_json(final_report, result)

            with zipfile.ZipFile(
                local_package,
                "x",
                zipfile.ZIP_DEFLATED,
            ) as archive:
                archive.write(
                    local_video,
                    video.name,
                )

                archive.write(
                    final_report,
                    report.name,
                )

            copy_exclusive(local_video, video)
            copy_exclusive(final_report, report)

            validate_local_video(
                request,
                result,
                video,
            )

            copy_exclusive(local_package, package)

            write_json(
                completed,
                {
                    **identity,
                    "status": "COMPLETED",
                    "technical_status": "TECHNICAL_PASS",
                    "video_sha256": validation["video_sha256"],
                    "package": package.name,
                    "orchestration_seconds": round(
                        time.monotonic() - started, 2
                    ),
                },
            )

    except Exception as error:
        write_json(
            failed,
            {
                **identity,
                "status": "FAILED",
                "phase": phase,
                "error_type": type(error).__name__,
                "elapsed_seconds": round(
                    time.monotonic() - started, 2
                ),
            },
        )

        raise

    print("BIBLR_EXECUTOR_PASS", flush=True)
    print("RETURN_PACKAGE:", package, flush=True)

    return package


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("request", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("model_root", type=Path)

    args = parser.parse_args()

    execute(
        args.request,
        args.root,
        args.model_root,
    )


if __name__ == "__main__":
    main()
