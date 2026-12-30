"""Join animated clips into one captioned draft. FFmpeg only: no model, no network.

    python -m labs.mvp4.assemble_sequence PLAN.toml CLIPS_DIR OUT.mp4
"""
from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

CLIP_S = 5.0
FONT = "DejaVu Serif"


def _time(seconds: float) -> str:
    return f"{int(seconds // 3600)}:{int(seconds % 3600 // 60):02}:{seconds % 60:05.2f}"


def ass(cues: list[tuple[float, float, str]]) -> str:
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 0\n\n[V4+ Styles]\n"
            "Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,"
            "Alignment,MarginL,MarginR,MarginV\n"
            f"Style: L,{FONT},50,&H00EEF8FF,&H64000000,&H64000000,0,1,2.5,1,2,220,220,64\n\n[Events]\n"
            "Format: Layer,Start,End,Style,Text\n")
    for _, _, text in cues:
        if any(char in text for char in "{}\\\n"):
            raise ValueError("caption must be plain text")
    return head + "".join(f"Dialogue: 0,{_time(start)},{_time(end)},L,{{\\fad(200,200)}}{text}\n" for start, end, text in cues)


def captions(texts: list[str], clip_s: float) -> str:
    return ass([(i * clip_s + .25, (i + 1) * clip_s - .35, text) for i, text in enumerate(texts)])


def command(clips: list[Path], subtitles: Path, target: Path) -> list[str]:
    parts, joined, total = [], "", len(clips) * CLIP_S
    for i, _ in enumerate(clips):
        # same treatment for every clip: larger, a little sharper and with more contrast
        parts.append(f"[{i}:v]trim=duration={CLIP_S},setpts=PTS-STARTPTS,scale=1920:1080:flags=lanczos,"
                     f"unsharp=5:5:0.7:3:3:0,eq=contrast=1.08:saturation=1.08:gamma=0.98,fps=24,setsar=1[v{i}]")
        parts.append(f"[{i}:a]atrim=duration={CLIP_S},asetpts=PTS-STARTPTS,aresample=48000,"
                     f"aformat=channel_layouts=stereo,apad=whole_dur={CLIP_S},afade=t=in:d=0.12,"
                     f"afade=t=out:st={CLIP_S - .12}:d=0.12[a{i}]")
        joined += f"[v{i}][a{i}]"
    parts.append(f"{joined}concat=n={len(clips)}:v=1:a=1[v][a]")
    parts.append(f"[v]ass={subtitles.name},fade=t=in:d=0.5,fade=t=out:st={total - .8}:d=0.8,format=yuv420p[vo]")
    parts.append(f"[a]loudnorm=I=-18:TP=-2,afade=t=out:st={total - .8}:d=0.8,aresample=48000[ao]")
    inputs = [arg for clip in clips for arg in ("-i", str(clip))]
    return ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(parts), "-map", "[vo]", "-map", "[ao]",
            "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart", str(target)]


def main(argv: list[str]) -> int:
    plan = tomllib.loads(Path(argv[0]).read_text(encoding="utf-8"))
    folder, target = Path(argv[1]).resolve(), Path(argv[2]).resolve()
    clips = [folder / f"{scene['id']}.mp4" for scene in plan["cenas"]]
    missing = [clip.stem for clip in clips if not clip.is_file()]
    if missing:
        print("BLOCKED: missing clips", ", ".join(missing))
        return 2
    subtitles = folder / "legendas.ass"
    subtitles.write_text(captions([scene["legenda"] for scene in plan["cenas"]], CLIP_S), encoding="utf-8")
    subprocess.run(command(clips, subtitles, target), cwd=folder, check=True, timeout=1200)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
