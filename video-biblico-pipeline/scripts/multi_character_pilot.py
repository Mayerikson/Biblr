
import sys
import argparse
import io
import time
import json
import hashlib
import wave
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image, ImageDraw
from vbp.config import load_config
from vbp.renderers import load_renderer, RenderRequest
from vbp import config
from vbp.pilot_native import import_native_manifest

# Impede o carregamento do .env neste processo experimental.
config.load_dotenv = lambda *a, **k: None

W, H, FPS = 1920, 1080, 25
FRAMES = 100
OVERSCAN = 128

parser = argparse.ArgumentParser(description='Existing offline multi-character pilot')
parser.add_argument('--audio-manifest', type=Path, help='Local reviewed WAV manifest; no provider calls')
parser.add_argument('--native-manifest', type=Path, help='Local native MP4 manifest; no provider calls')
args = parser.parse_args()

# Validate all inputs before creating the episode workspace.
voice_inputs = {}
if args.audio_manifest:
    with args.audio_manifest.open('rb') as handle:
        payload = handle.read(16385)
    if len(payload) > 16384:
        raise ValueError('Manifest exceeds pilot limit')
    manifest = json.loads(payload)
    if not isinstance(manifest, list) or len(manifest) != 3:
        raise ValueError('Expected three scene audio entries')
    for entry in manifest:
        if not isinstance(entry, dict) or set(entry) != {'scene', 'text', 'wav', 'sha256'}:
            raise ValueError('Invalid manifest entry')
        shot = entry['scene']
        if type(shot) is not int or shot not in (1, 2, 3) or shot in voice_inputs:
            raise ValueError('Invalid or duplicate scene')
        text = entry['text']
        if not isinstance(text, str) or not text.strip() or len(text) > 300:
            raise ValueError('Invalid scene text')
        name = entry['wav']
        if not isinstance(name, str) or Path(name).name != name or not name.endswith('.wav') or '/' in name or '\\' in name:
            raise ValueError('Expected local WAV filename')
        source = args.audio_manifest.parent / name
        if source.is_symlink() or not source.is_file():
            raise ValueError('Expected regular local WAV')
        with source.open('rb') as handle:
            raw = handle.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError('WAV exceeds pilot limit')
        digest = hashlib.sha256(raw).hexdigest()
        if digest != entry['sha256']:
            raise ValueError('Audio digest mismatch')
        with wave.open(io.BytesIO(raw), 'rb') as audio:
            if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate(), audio.getnframes()) != (1, 2, 44100, 176400):
                raise ValueError('Expected four-second mono PCM16 44100 Hz WAV')
            if len(audio.readframes(176400)) != 352800:
                raise ValueError('Truncated WAV')
        voice_inputs[shot] = (text, raw, digest)

root = Path(__file__).resolve().parents[1] / "workspace" / "multi-character-pilot"
ep = root / datetime.now().strftime("pilot-%Y%m%d-%H%M%S")
native_inputs = {}
if ep.exists():
    raise FileExistsError(ep)
if args.native_manifest:
    native_inputs = import_native_manifest(args.native_manifest, ep)
else:
    ep.mkdir(parents=True, exist_ok=False)
(ep / "audio").mkdir()


cfg = load_config(
    path=ep / "isolated.toml",
    overrides={
        "geral": {"workspace": str(ep)},
        "video": {
            "largura": W,
            "altura": H,
            "fps": FPS,
            **({"continuous_shot_clock": True} if native_inputs else {}),
        },
        "imagens": {"provedor": "placeholder"},
        "narracao": {"provedor": "silencio"},
    },
)

# id, parent, x, y, width, height
anatomy = [
    ("body", None, 0, 0, 120, 190),
    ("head", "body", 0, -65, 100, 115),
    ("arm_l", "body", -52, 30, 48, 105),
    ("forearm_l", "arm_l", 0, 85, 40, 100),
    ("arm_r", "body", 52, 30, 48, 105),
    ("forearm_r", "arm_r", 0, 85, 40, 100),
    ("thigh_l", "body", -30, 160, 55, 130),
    ("leg_l", "thigh_l", 0, 110, 46, 135),
    ("thigh_r", "body", 30, 160, 55, 130),
    ("leg_r", "thigh_r", 0, 110, 46, 135),
]

def sprite(name, w, h, color, facing):
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)

    if name == "head":
        d.ellipse(
            (8, 5, w - 9, h - 8),
            fill=(218, 177, 136, 255),
        )
        d.pieslice(
            (8, 5, w - 9, h - 8),
            180, 360,
            fill=(55, 42, 35, 255),
        )
        eye = 65 if facing == 1 else 35
        d.ellipse(
            (eye - 4, 48, eye + 4, 56),
            fill=(25, 25, 30, 255),
        )
        d.line(
            (eye - 7, 78, eye + 7, 78),
            fill=(90, 50, 40, 255),
            width=3,
        )
    else:
        fill = color
        if name.startswith(("thigh", "leg")):
            fill = (50, 65, 85, 255)
        elif name.startswith("forearm"):
            fill = tuple(min(255, c + 20) for c in color[:3]) + (255,)

        d.rounded_rectangle(
            (3, 3, w - 4, h - 4),
            radius=min(w // 3, 20),
            fill=fill,
            outline=(25, 35, 45, 255),
            width=3,
        )
    return im

def angles(name, shot, actor):
    sign = 1 if actor == "actor_a" else -1

    if shot == 1:
        if name.endswith("_l"):
            return [0, 14 * sign, 0, -14 * sign, 0]
        if name.endswith("_r"):
            return [0, -14 * sign, 0, 14 * sign, 0]

    if shot == 2:
        if actor == "actor_a" and name == "arm_r":
            return [0, 0, -65, -65, 0]
        if actor == "actor_a" and name == "forearm_r":
            return [0, 0, -30, -30, 0]
        if actor == "actor_b" and name == "arm_l":
            return [0, 0, 0, 55, 0]

    if shot == 3:
        if name == "head" and actor == "actor_b":
            return [0, 8, -8, 8, 0]
        if name == "arm_l" and actor == "actor_b":
            return [0, 30, 55, 30, 0]

    return [0, 0, 0, 0, 0]

scenes = []

for shot in range(1, 4):
    stem = f"cena_{shot:03d}"
    layers = ep / "imagens" / "layers" / stem
    actors = ep / "imagens" / "characters" / stem
    layers.mkdir(parents=True)
    actors.mkdir(parents=True)

    bg = Image.new("RGB", (W + OVERSCAN, H), (36, 57, 76))
    d = ImageDraw.Draw(bg)

    d.rectangle(
        (0, 790, W + OVERSCAN, H),
        fill=(75, 82, 88),
    )

    for x in range(80, W + OVERSCAN, 300):
        d.rectangle(
            (x, 80, x + 24, 790),
            fill=(48, 73, 91),
        )

    bg.save(layers / "background.png")
    bg.crop((64, 0, W + 64, H)).save(
        ep / "imagens" / f"{stem}.png"
    )

    mid = Image.new("RGBA", bg.size)
    md = ImageDraw.Draw(mid)
    md.rectangle(
        (160, 660, 380, 790),
        fill=(80, 105, 120, 255),
    )
    mid.save(layers / "middle.png")

    fg = Image.new("RGBA", bg.size)
    fd = ImageDraw.Draw(fg)
    fd.rectangle(
        (0, 950, W + OVERSCAN, H),
        fill=(28, 42, 54, 255),
    )
    fg.save(layers / "foreground.png")

    rigs = []

    for actor, color, facing in [
        ("actor_a", (205, 145, 55, 255), 1),
        ("actor_b", (55, 155, 205, 255), -1),
    ]:
        parts = []
        scale = {1: 1.0, 2: 1.65, 3: 2.2}[shot]

        for name, parent, x, y, w, h in anatomy:
            sprite(name, w, h, color, facing).save(
                actors / f"{actor}__{name}.png"
            )

            rotations = angles(name, shot, actor)
            keys = []

            for j, frame in enumerate([0, 24, 49, 74, 99]):
                px, py, sc = x, y, 1.0

                if parent is None:
                    sc = scale
                    if shot == 1:
                        px = (
                            570 + 120 * j / 4
                            if facing == 1
                            else 1350 - 120 * j / 4
                        )
                        py = 410
                    elif shot == 2:
                        px = 650 if facing == 1 else 1270
                        py = 440
                    else:
                        px = 120 if facing == 1 else 1180
                        py = 470

                keys.append({
                    "frame": frame,
                    "x": px,
                    "y": py,
                    "scale": sc,
                    "rotation": rotations[j],
                })

            parts.append({
                "id": name,
                "parent": parent,
                "pivot": [w // 2, h - 10 if name == "head" else 10],
                "keyframes": keys,
            })

        rigs.append({"id": actor, "parts": parts})

    if shot == 3:
        rigs.reverse()

    target = ep / "audio" / f"{stem}.wav"
    if voice_inputs:
        target.write_bytes(voice_inputs[shot][1])
    else:
        with wave.open(str(target), "wb") as audio:
            audio.setparams((1, 2, 44100, 0, "NONE", "not compressed"))
            audio.writeframes(bytes(44100 * 4 * 2))

    scenes.append({
        "id": shot,
        "texto": voice_inputs[shot][0] if voice_inputs else [
            "Aproximacao",
            "Gesto e resposta",
            "Reacao",
        ][shot - 1],
        "plano": "medio",
        "movimento": "static",
        "layered_motion": {
            "overscan": OVERSCAN,
            "offsets": [-12, 20, 45],
        },
        "multi_character_rigging": rigs,
    })

    if shot in native_inputs:
        scenes[-1].pop("layered_motion")
        scenes[-1].pop("multi_character_rigging")
        scenes[-1]["native_clip"] = native_inputs[shot]["file"]

    print("SCENE_PREPARED", shot, flush=True)

board = {"cenas": scenes}

(ep / "pilot-storyboard.json").write_text(
    json.dumps(board, indent=2),
    encoding="utf-8",
)

renderer = load_renderer(cfg)
request = RenderRequest(board, ep, cfg, "multi-character-pilot")

errors = renderer.validate(request)
if errors:
    raise RuntimeError(errors)

print("RENDER_STARTED", flush=True)
start = time.perf_counter()
result = renderer.render(request)
elapsed = time.perf_counter() - start

video = ep / "video.mp4"

report = {
    "video": str(video),
    "elapsed_seconds": round(elapsed, 3),
    "expected_frames": 300,
    "processing_fps": round(300 / elapsed, 2),
    "bytes": video.stat().st_size,
    "sha256": hashlib.sha256(video.read_bytes()).hexdigest(),
    "renderer_result": result,
    "artistic_review": "NOT_ASSESSED",
    "audio_mode": "local_import" if voice_inputs else "silence",
    "audio_sha256": {str(k): v[2] for k, v in voice_inputs.items()},
    "voice_rights": "NOT_ASSESSED",
    "external_provider_calls": 0,
    "native_assets": native_inputs,
    "visual_mode": "hybrid" if 0 < len(native_inputs) < 3 else ("native" if native_inputs else "rigged"),
    "publication_eligible": False,
}

(ep / "pilot-report.json").write_text(
    json.dumps(report, indent=2, default=str),
    encoding="utf-8",
)

print(json.dumps(report, indent=2, default=str))
