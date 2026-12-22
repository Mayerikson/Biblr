"""A2 informative-motion technical baseline; not artistic qualification."""
import argparse
import hashlib
import json
import subprocess
import time
import sys
import threading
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


def fixture_root_x(start, end, frame):
    t = min(frame / 128, 1)
    return start + (end - start) * t*t*(3-2*t)


def fixture_foot(start, end, frame, right):
    # Eight-frame alternating support intervals; world-space anchors.
    from math import sin, pi
    lane = 34 if right else -34
    if frame >= 128:
        return fixture_root_x(start, end, 128 if right else 120) + lane, 0
    phase = frame // 8
    swing = (phase % 2 == 1) == right
    a = phase * 8
    if swing:
        before = max(0, a - 8)
        after = min(128, a + 8)
        u = (frame-a)/8
        x = fixture_root_x(start, end, before) + (fixture_root_x(start, end, after)-fixture_root_x(start, end, before))*u*u*(3-2*u)
        return x + lane, 8*sin(pi*u)
    return fixture_root_x(start, end, a) + lane, 0


def character_frames(case_id):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from vbp.character_rigging import compose_multi_rig_frame, resolve_rig_pose
    background = light_camera_frame(0)
    rigs, assets = [], {}
    for name, color, start, end in [("explorer", "#bd894b", 340, 600),
                                     ("robot", "#729bb6", 850, 856)][:1 if case_id == "single-character" else 2]:
        parts = []
        sprites = {}
        for joint, parent, size, pivot, offset in [
            ("body", None, (90, 130), (45, 20), (start, 350)),
            ("head", "body", (70, 70), (35, 60), (0, -5)),
            ("arm", "body", (32, 100), (16, 10), (40 if name == "explorer" else -40, 20)),
            ("leg_l", "body", (30, 125), (15, 10), (-22, 105)),
            ("leg_r", "body", (30, 125), (15, 10), (22, 105)),
        ]:
            sprite = Image.new("RGBA", size)
            ImageDraw.Draw(sprite).rounded_rectangle((1, 1, size[0]-2, size[1]-2), radius=12, fill=color)
            if case_id == "interaction" and name == "explorer" and joint.startswith("leg"):
                sprite = Image.new("RGBA", size)  # articulated overlay below
            sprites[joint] = (sprite, pivot)
            keys = []
            for j, frame in enumerate((0, 32, 64, 96, 128, 160, 191)):
                x, y = offset
                rotation = 0
                if parent is None:
                    x = start + (end-start)*min(j/4, 1)
                elif joint.startswith("leg") and j < 5:
                    # Keep the legs in separate lanes in this front-facing fixture.
                    # Alternate lift rather than inward rotation (which crosses feet).
                    if case_id == "interaction":
                        lift = (0, 8, 0, 8, 0)[j] if joint == "leg_l" else (0, 0, 8, 0, 0)[j]
                        y -= lift if name == "explorer" else 0
                    else:
                        rotation = (0, 18, -18, 18, 0)[j] * (1 if joint == "leg_l" else -1)
                elif joint == "arm" and case_id == "interaction":
                    rotation = (0, 0, 0, 0, 90 if name == "explorer" else -90, 90 if name == "explorer" else -90, 0)[j]
                keys.append(dict(frame=frame, x=x, y=y, scale=1, rotation=rotation))
            if case_id == "interaction" and name == "explorer" and (parent is None or joint.startswith("leg")):
                keys = []
                for frame in (*range(0, 129, 2), 160, 191):
                    root = fixture_root_x(start, end, frame)
                    if parent is None:
                        x, y = root, offset[1]
                    else:
                        foot, lift = fixture_foot(start, end, frame, joint == "leg_r")
                        x, y = foot-root, offset[1]-lift
                    keys.append(dict(frame=frame, x=x, y=y, scale=1, rotation=0))
            parts.append(dict(id=joint, parent=parent, keyframes=keys))
        rigs.append(dict(id=name, parts=parts))
        assets[name] = sprites
    previous_feet = {}
    for i in range(192):
        if case_id == "interaction":
            resolved = {}
            for rig in rigs:
                pose = resolve_rig_pose(rig["parts"], 192, i)
                resolved[rig["id"]] = pose
                left, right = pose["leg_l"], pose["leg_r"]
                if right["x"] - left["x"] < 30 or abs(left["rotation"]) > 0.001 or abs(right["rotation"]) > 0.001:
                    raise RuntimeError("front-facing gait lane regression")
                if rig["id"] == "explorer":
                    for joint in ("leg_l", "leg_r"):
                        foot = pose[joint]
                        right_leg = joint == "leg_r"
                        expected_x, _ = fixture_foot(340, 600, i, right_leg)
                        supporting = i >= 128 or ((i // 8 % 2 == 1) != right_leg)
                        if supporting and (abs(foot["x"]-expected_x)>0.01 or abs(foot["y"]-455)>0.01):
                            raise RuntimeError("explicit support anchor regression")
                        prior = previous_feet.get(joint)
                        if prior and abs(foot["y"]-455) < 0.001 and abs(prior["y"]-455) < 0.001 and abs(foot["x"]-prior["x"]) > 0.01:
                            raise RuntimeError("planted foot drift")
                        previous_feet[joint] = foot
        image = compose_multi_rig_frame(background, rigs, assets, 192, i).convert("RGB")
        if case_id == "interaction":
            # Two equal-length segments, solved from actual interpolated ankle
            # and fixed hip. Draw connected capsules using the existing Pillow backend.
            from math import hypot, sqrt
            pose = resolved["explorer"]
            draw = ImageDraw.Draw(image)
            for joint, lane, bend in (("leg_l", -22, -1), ("leg_r", 22, 1)):
                rest = max(0, min(1, (i-120)/8))
                rest = rest*rest*(3-2*rest)
                hip = (pose["body"]["x"] + lane, pose["body"]["y"] + 105 - 9*rest)
                ankle = (pose[joint]["x"], pose[joint]["y"] + 105)
                dx, dy = ankle[0]-hip[0], ankle[1]-hip[1]
                distance = hypot(dx, dy)
                length = 58
                if not 0 < distance <= 2*length:
                    raise RuntimeError("leg target outside articulated reach")
                h = sqrt(max(0, length*length-distance*distance/4))
                knee = ((hip[0]+ankle[0])/2 + bend*dy/distance*h,
                        (hip[1]+ankle[1])/2 - bend*dx/distance*h)
                if any(abs(hypot(a[0]-b[0], a[1]-b[1])-length)>0.001
                       for a,b in ((hip,knee),(knee,ankle))):
                    raise RuntimeError("articulated segment length regression")
                points = [tuple(round(v) for v in p) for p in (hip,knee,ankle)]
                draw.line(points, fill="#bd894b", width=24, joint="curve")
                for x,y in points:
                    draw.ellipse((x-12,y-12,x+12,y+12), fill="#bd894b")
            # A single prop, attached to the donor then receiver. Blend between
            # hand positions during the transfer interval; not a physics solver.
            from math import radians, sin, cos
            def hand(rig):
                pose = resolved[rig["id"]]["arm"]
                angle = radians(pose["rotation"])
                # Match the compositor: positive rotation maps local +Y to +X.
                # Use the actual sprite endpoint, not a fixed 90px offset.
                sprite, pivot = assets[rig["id"]]["arm"]
                reach = (sprite.height - 2 - pivot[1]) * pose["scale"]
                return (pose["x"] + reach * sin(angle),
                        pose["y"] + reach * cos(angle))
            a, b = map(hand, rigs)
            if 128 <= i <= 144 and (a[0] > b[0] or abs(a[1] - b[1]) > 1 or b[0] - a[0] > 24):
                raise RuntimeError("handoff contact geometry regression")
            u = max(0, min(1, (i - 128) / 16))
            u = u * u * (3 - 2 * u)
            x, y = (round(a[k] + (b[k] - a[k]) * u) for k in (0, 1))
            ImageDraw.Draw(image).rectangle((x-12, y-12, x+12, y+12), fill="#2563eb", outline="#93c5fd", width=2)
        yield image


def render(output: Path, case_id="informative-motion"):
    if case_id not in ("informative-motion", "light-camera", "single-character", "interaction"):
        raise ValueError("unknown baseline case")
    output.mkdir(exist_ok=False)
    video = output / (case_id + ".mp4")
    font = ImageFont.load_default(size=36)
    frames = character_frames(case_id) if case_id in ('single-character', 'interaction') else None
    start = time.perf_counter()
    with subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo",
                           "-pixel_format", "rgb24", "-video_size", "1280x720",
                           "-framerate", "24", "-i", "pipe:0", "-an", "-c:v", "libx264",
                           "-threads", "2", "-preset", "fast", "-pix_fmt", "yuv420p",
                           "-n", str(video)], stdin=subprocess.PIPE) as proc:
        expired = threading.Event()
        def stop_encoder():
            expired.set()
            try:
                proc.kill()
            except OSError:
                pass
        watchdog = threading.Timer(120, stop_encoder)
        watchdog.daemon = True
        watchdog.start()
        try:
            for i in range(192):
                if expired.is_set():
                    raise RuntimeError("baseline encoding timeout")
                if frames is not None:
                    proc.stdin.write(next(frames).tobytes())
                    continue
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
            if proc.wait(timeout=60) or expired.is_set():
                raise RuntimeError("FFmpeg failed")
        except BaseException:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            video.unlink(missing_ok=True)
            raise
        finally:
            watchdog.cancel()
            watchdog.join()
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error",
        "-show_streams", "-show_format", "-of", "json", str(video)], timeout=30))
    streams = probe.get("streams", [])
    if len(streams) != 1 or any(streams[0].get(k) != v for k, v in {"codec_name": "h264", "width": 1280, "height": 720, "avg_frame_rate": "24/1", "nb_frames": "192"}.items()):
        raise RuntimeError("unexpected baseline video metadata")
    report = {"case_id": case_id, "dataset_version": "v4.2.2" if case_id == "interaction" else "v1",
              "technical_status": "METADATA_VERIFIED", "technique": "Pillow/FFmpeg", "expected_frames": 192,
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
    parser.add_argument("--case", choices=("informative-motion", "light-camera", "single-character", "interaction"), default="informative-motion")
    args = parser.parse_args()
    print(json.dumps(render(args.output, args.case), indent=2))
