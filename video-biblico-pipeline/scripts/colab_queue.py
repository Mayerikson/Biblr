"""Run every staged request of one Biblr GPU package, once each."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from scripts.colab_execute import execute


def gpu_ready():
    return bool(shutil.which("nvidia-smi")) and subprocess.run(
        ["nvidia-smi", "-L"], capture_output=True).returncode == 0


def run(package_dir, root, model_root, runner=execute):
    """Never retries: a request that already started keeps its recorded outcome."""
    results = []

    for folder in sorted(Path(package_dir, "pedidos").iterdir()):
        request_id = folder.name
        returned = Path(root) / "returns" / (request_id + "-RETURN.zip")
        started = Path(root) / "checkpoints" / (request_id + ".started.json")

        if returned.is_file():
            outcome = "JA_CONCLUIDO"
        elif started.is_file():
            outcome = "JA_TENTADO"
        else:
            try:
                runner(folder / (request_id + ".json"), root, model_root)
                outcome = "CONCLUIDO"
            except Exception as error:
                outcome = f"FALHOU: {type(error).__name__}: {error}"[:300]

        print(request_id, outcome, flush=True)
        results.append({"request_id": request_id, "outcome": outcome})

    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package_dir", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("model_root", type=Path)
    args = parser.parse_args()

    if not gpu_ready():
        raise SystemExit("GPU indisponível: nada foi executado nem marcado como tentado")

    results = run(args.package_dir, args.root, args.model_root)
    print(json.dumps(results, indent=2))
    raise SystemExit(any(r["outcome"].startswith("FALHOU") for r in results))


if __name__ == "__main__":
    main()
