"""A2 informative-motion technical baseline; not artistic qualification."""
import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def light_camera_frame(i):
    # Stylized planar room, fixed lighting baked into an original background.
    room = Image.new("RGB", (1440, 720), "#394657")
    d = ImageDraw.Draw(room)
    d.rectangle((0, 490, 1440, 720), fill="#273342")
    d.rectangle((180, 85, 480, 390), fill="#f4d6a0")
    d.line((330, 85, 330, 390), fill="#68747c", width=12)
    d.line((180, 237, 480, 237), fill="#68747c", width=12)
    d.polygon([(180, 390), (480, 390), (1050, 720), (530, 720)], fill="#a28d6d")
    d.polygon([(650, 550), (780, 550), (1020, 650), (890, 650)], fill="#343d46")
    d.rectangle((650, 350, 780, 550), fill="#8b7966")
    d.polygon([(650, 350), (690, 320), (820, 320), (780, 350)], fill="#c4ad8c")
    d.polygon([(780, 350), (820, 320), (820, 520), (780, 550)], fill="#505764")
    x = round(160 * (i / 191))
    return room.crop((x, 0, x + 1280, 720))


def render(output: Path, case_id="informative-motion"):
    if case_id not in ("informative-motion", "light-camera"):
        raise ValueError("unknown baseline case")
    output.mkdir(exist_ok=False)
    video = output / (case_id + ".mp4")
    font = ImageFont.load_default(size=36)
    start = time.perf_counter()
    with subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo",
                           "-pixel_format", "rgb24", "-video_size", "1280x720",
                           "-framerate", "24", "-i", "pipe:0", "-an", "-c:v", "libx264",
                           "-threads", "2", "-preset", "fast", "-pix_fmt", "yuv420p",
                           "-n", str(video)], stdin=subprocess.PIPE) as proc:
        try:
            for i in range(192):
                if case_id == "light-camera":
                    proc.stdin.write(light_camera_frame(i).tobytes())
                    continue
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
    report = {"case_id": case_id, "dataset_version": "v1",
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
    parser.add_argument("--case", choices=("informative-motion", "light-camera"), default="informative-motion")
    args = parser.parse_args()
    print(json.dumps(render(args.output, args.case), indent=2))
