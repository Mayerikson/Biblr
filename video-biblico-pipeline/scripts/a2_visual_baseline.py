"""A2 informative-motion technical baseline; not artistic qualification."""
import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def render(output: Path):
    output.mkdir(exist_ok=False)
    video = output / "informative-motion.mp4"
    font = ImageFont.load_default(size=36)
    start = time.perf_counter()
    with subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo",
                           "-pixel_format", "rgb24", "-video_size", "1280x720",
                           "-framerate", "24", "-i", "pipe:0", "-an", "-c:v", "libx264",
                           "-threads", "2", "-preset", "fast", "-pix_fmt", "yuv420p",
                           "-n", str(video)], stdin=subprocess.PIPE) as proc:
        try:
            for i in range(192):
                image = Image.new("RGB", (1280, 720), "#182535")
                draw = ImageDraw.Draw(image)
                progress = min(1, i / 120)
                progress = progress * progress * (3 - 2 * progress)
                for x, value in zip((260, 560, 860), (20, 40, 60)):
                    height = round(value * 7 * progress)
                    draw.rectangle((x, 600-height, x+150, 600), fill="#68b7df")
                    draw.text((x+75, 640), str(value), font=font, anchor="mm", fill="white")
                proc.stdin.write(image.tobytes())
            proc.stdin.close()
            if proc.wait(timeout=60):
                raise RuntimeError("FFmpeg failed")
        finally:
            if proc.poll() is None:
                proc.kill()
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error",
        "-show_streams", "-show_format", "-of", "json", str(video)], timeout=30))
    report = {"case_id": "informative-motion", "dataset_version": "v1",
              "technique": "Pillow/FFmpeg", "expected_frames": 192,
              "elapsed_seconds": time.perf_counter()-start,
              "output_sha256": hashlib.sha256(video.read_bytes()).hexdigest(),
              "ffmpeg_version": subprocess.check_output(["ffmpeg", "-version"], timeout=10).decode().splitlines()[0],
              "probe": probe, "external_cost_brl": 0,
              "artistic_review": "NOT_ASSESSED", "production_approved": False}
    (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(render(args.output), indent=2))
