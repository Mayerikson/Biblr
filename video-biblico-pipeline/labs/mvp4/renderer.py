"""Turn an approved Studio draft (script, stills, narration) into a video with real motion.

    python -m labs.mvp4.renderer voz     STUDIO_DIR OUT_DIR ZONOS_DIR  # no GPU; with VOZ_ID, uses ElevenLabs
    python -m labs.mvp4.renderer plano   STUDIO_DIR OUT_DIR            # timing and motion text, no GPU
    python -m labs.mvp4.renderer gerar   STUDIO_DIR PLANO.json OUT_DIR 1,2,3
    python -m labs.mvp4.renderer montar  STUDIO_DIR PLANO.json CLIPS_DIR OUT.mp4 [1,2,3]

Each command is one stage and stops at its end, so a person can look before GPU time is
spent on the next one. STUDIO_DIR holds the files of a draft release made by studio.yml:
storyboard.json, legendas.srt, video.mp4 and the stills of quadros.zip. When the voice
stage was run, its narracao.wav and legendas.srt take the place of the Studio's.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

from labs.mvp4.assemble_sequence import ass

FPS = 24
MAX_FRAMES = 121
SLOWEST = 1.25         # a clip may be slowed this much to fit the voice; beyond that it needs a new clip
TAIL = 1.0             # breath after the last word, so the closing fade does not cover it
VOICE_BLOCK = 420      # characters per continuous take; long takes lose clarity
PAUSE = 0.35           # seconds between takes
MAX_CLIPS = 5          # about 4 h 30 of GPU: what one GitHub job can wait for
SHARP_MIN = 0.25       # share of the still's detail. LTX, refused as dull: 0.12-0.17. Kaggle, score 4: 0.34-0.47
MOTION_MIN = 0.35      # mean change between frames; the accepted clips had 1.7 to 3.3
OLLAMA = "http://127.0.0.1:11434/api/chat"
FALLBACK = {
    True: {"acoes": ["The person breathes slowly, blinks naturally and gently turns the head and eyes toward the main object.",
                     "The person keeps looking at the same point, breathing calmly, with a slight change of expression."],
           "parado": "The hands and every object stay where they are.",
           "fundo": "The light flickers softly in the background."},
    False: {"acoes": ["The scene moves slowly and naturally, with one gentle continuous motion.",
                      "The same gentle motion continues and slowly settles."],
            "parado": "Every solid object stays where it is.", "fundo": "The light flickers softly."},
}
RULES = """You direct an image-to-video model. It receives one still picture and animates it. A long scene is made of
clips that continue one another, about five seconds each.
Write in English, in plain sentences, only about movement. Rules:
- acoes: a list with exactly the number of clips asked. Each item is ONE slow, simple, physically possible action.
  The first starts from the still. Each next one continues where the previous ended and never repeats it.
  If there is a person, move the head and the eyes clearly toward what matters in the narration. When the narration
  says the person looks at something, the eyes reach it and stay there until the last clip ends. The face stays visible.
  Hands may hold an object but do not turn, fold, swap or shuffle it.
- parado: name the hands and objects that must stay still.
- fundo: one small natural movement in the background (light, water, wind, fabric).
Never mention camera moves, cuts, new people, new objects, text or sound. Each text: 8 to 40 words."""


def _plain(text: str) -> str:
    return re.sub(r"\W+", "", text).lower()


def cues(srt: str) -> list[tuple[float, float, str]]:
    found = []
    for block in re.split(r"\n\s*\n", srt.replace("\r", "").strip()):
        lines = block.split("\n")
        stamps = re.findall(r"(\d+):(\d\d):(\d\d),(\d{3})", lines[1])
        start, end = (int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000 for h, m, s, ms in stamps)
        found.append((start, end, " ".join(lines[2:]).strip()))
    return found


def timing(scenes: list[dict], captions: list[tuple[float, float, str]], total: float) -> list[tuple[float, float]]:
    """Start and end of each scene, from the captions of the narration the Founder already heard."""
    ends, position = [], 0
    for scene in scenes:
        target, text = _plain(scene["texto"]), ""
        while text != target:
            if position == len(captions) or not target.startswith(text):
                raise ValueError(f"captions do not match scene {scene['id']}")
            text += _plain(captions[position][2])
            position += 1
        ends.append(captions[position - 1][1])
    if position != len(captions):
        raise ValueError("captions left without a scene")
    ends[-1] = max(ends[-1], total)
    return list(zip([0.0, *ends[:-1]], ends))


def blocks(scenes: list[dict]) -> list[list[dict]]:
    """Whole scenes grouped into takes of comfortable length."""
    groups, size = [[]], 0
    for scene in scenes:
        if groups[-1] and size + len(scene["texto"]) > VOICE_BLOCK:
            groups.append([])
            size = 0
        groups[-1].append(scene)
        size += len(scene["texto"])
    return groups


def phrases(words: list[dict], limit: int = 62) -> list[tuple[float, float, str]]:
    """Captions from timed words: a line ends at punctuation or before it gets too long."""
    lines, line = [], []
    for word in words:
        if line and len(" ".join(w["palavra"] for w in [*line, word])) > limit:
            lines.append(line)
            line = []
        line.append(word)
        if word["palavra"][-1] in ".!?;:" or (word["palavra"][-1] == "," and len(line) >= 5):
            lines.append(line)
            line = []
    if line:
        lines.append(line)
    return [(line[0]["inicio"], line[-1]["fim"], " ".join(w["palavra"] for w in line)) for line in lines]


def tidy(lines: list[tuple[float, float, str]]) -> list[tuple[float, float, str]]:
    """No word left alone on screen: a short tail goes back to the line before it."""
    done: list[tuple[float, float, str]] = []
    for start, end, text in lines:
        if done and len(text) <= 14 and done[-1][2][-1] not in ".!?" and len(done[-1][2]) + len(text) < 74:
            done[-1] = (done[-1][0], end, f"{done[-1][2]} {text}")
        else:
            done.append((start, end, text))
    return done


def to_srt(lines: list[tuple[float, float, str]]) -> str:
    def stamp(value: float) -> str:
        ms = round(value * 1000)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"

    return "\n".join(f"{n}\n{stamp(a)} --> {stamp(b)}\n{text}\n" for n, (a, b, text) in enumerate(lines, 1))


def join_captions(found: list[tuple[float, float, str]], total: float) -> list[tuple[float, float, str]]:
    """Each caption stays until the next one starts, so scene cuts fall inside the pauses."""
    starts = [0.0, *[max(prev[1], (prev[1] + line[0]) / 2) for prev, line in zip(found, found[1:])], total]
    return [(starts[n], starts[n + 1], line[2]) for n, line in enumerate(found)]


def narrate(studio: Path, out: Path, engine: Path, takes: int = 3) -> None:
    import numpy
    import soundfile

    from vbp.motor import voz

    board = json.loads((studio / "storyboard.json").read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=True)
    audio, lines, clock, report = [], [], 0.0, []
    for number, group in enumerate(blocks(board["cenas"]), 1):
        script, folder = {"trechos": [{"fala": scene["texto"]} for scene in group]}, out / f"bloco-{number}"
        chosen = voz.choose(script, voz.speak(script, engine, folder, takes), folder)
        sound, rate = soundfile.read(folder / chosen["arquivo"])
        for words in chosen["palavras"]:
            lines += [(a + clock, b + clock, text) for a, b, text in phrases(words)]
        audio += [sound, numpy.zeros(round(PAUSE * rate))]
        clock += len(sound) / rate + PAUSE
        report.append({"cenas": [scene["id"] for scene in group]} | {k: v for k, v in chosen.items() if k != "palavras"})
        shutil.rmtree(folder)
    soundfile.write(out / "narracao.wav", numpy.concatenate(audio), rate)
    lines = join_captions(lines, clock)
    timing(board["cenas"], lines, clock)  # refuses captions that differ from the approved script
    (out / "legendas.srt").write_text(to_srt(lines), encoding="utf-8")
    (out / "voz.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")


def narrate_eleven(studio: Path, out: Path, voice_id: str) -> None:
    from labs.mvp4 import voice_eleven

    board = json.loads((studio / "storyboard.json").read_text(encoding="utf-8"))
    audio, scenes, info = voice_eleven.speak([scene["texto"] for scene in board["cenas"]], voice_id)
    out.mkdir(parents=True, exist_ok=True)
    raw = out / "original.mp3"  # kept: it cost credits
    raw.write_bytes(audio)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-ac", "1", "-ar", "48000", str(out / "narracao.wav")],
                   check=True, timeout=300)
    total = seconds(out / "narracao.wav")
    lines = join_captions([line for words in scenes for line in phrases(words)], total)
    timing(board["cenas"], lines, total)
    (out / "legendas.srt").write_text(to_srt(lines), encoding="utf-8")
    (out / "voz.json").write_text(json.dumps(info | {"duracao": total, "palavras": scenes}, indent=1, ensure_ascii=False),
                                  encoding="utf-8")


def narration(studio: Path) -> Path:
    voice = studio / "narracao.wav"
    return voice if voice.is_file() else studio / "video.mp4"


def split(seconds: float) -> list[int]:
    """Frames of each clip. Long scenes become clips that continue one another."""
    parts = max(1, math.ceil(seconds * FPS / MAX_FRAMES))
    return [max(25, min(MAX_FRAMES, math.ceil((seconds * FPS / parts - 1) / 4) * 4 + 1))] * parts


def valid_motion(value: object, clips: int) -> bool:
    if not isinstance(value, dict) or set(value) != {"acoes", "parado", "fundo"}:
        return False
    texts = value["acoes"]
    if not isinstance(texts, list) or len(texts) != clips or len(set(map(str, texts))) != clips:
        return False
    return all(isinstance(text, str) and text.isascii() and 4 <= len(text.split()) <= 60 and "'''" not in text
               and not re.search(r"\b(camera|zoom|pan|cut to|caption|subtitle)\b", text, re.I)
               for text in [*texts, value["parado"], value["fundo"]])


def ask_llm(scene: dict, clips: int) -> str:
    frame = scene["quadro"]
    question = {"picture": frame["imagem"], "place": frame.get("lugar", ""), "person": frame.get("protagonista", "none"),
                "narration_in_portuguese": scene["texto"], "number_of_clips": clips}
    body = {
        "model": os.environ.get("STUDIO_LLM", "gemma4:12b"), "stream": False, "think": False,
        "options": {"temperature": 0.4, "seed": 7, "num_predict": 600},
        "format": {"type": "object", "required": ["acoes", "parado", "fundo"], "properties": {
            "acoes": {"type": "array", "items": {"type": "string"}, "minItems": clips, "maxItems": clips},
            "parado": {"type": "string"}, "fundo": {"type": "string"}}},
        "messages": [{"role": "system", "content": RULES}, {"role": "user", "content": json.dumps(question, ensure_ascii=False)}]}
    request = urllib.request.Request(OLLAMA, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=900) as reply:
        return json.load(reply)["message"]["content"]


def motion(scene: dict, clips: int, ask=ask_llm) -> tuple[dict, str]:
    for _ in range(2):
        try:
            value = json.loads(ask(scene, clips))
        except (OSError, ValueError, KeyError) as error:
            print(f"scene {scene['id']}: {type(error).__name__}", flush=True)
            continue
        if valid_motion(value, clips):
            return value, "ia_local"
    spare = FALLBACK[bool(scene["quadro"].get("pessoas"))]
    return spare | {"acoes": [spare["acoes"][min(part, 1)] for part in range(clips)]}, "padrao"


def prompt(scene: dict, move: dict, part: int) -> str:
    frame, person = scene["quadro"], scene["quadro"].get("pessoas")
    face = " The face stays visible. Both eyes are healthy, with clear pupils, and look at the same point." if person else ""
    who = f" {frame['protagonista']}" if person and frame.get("protagonista") else ""
    return (f"{frame['imagem'].strip().rstrip('.')}.{who} {move['acoes'][part]} {move['parado']} {move['fundo']}{face} "
            "The camera is locked on a tripod and does not move. Realistic, subtle, natural motion, sharp texture, "
            "continuous single shot.")


def still(studio: Path, scene_id: int) -> Path:
    return studio / f"cena_{scene_id:03}.png"


def adjust(studio: Path, changes: dict[str, str], stills: Path) -> None:
    """Founder's corrections on top of the approved draft: words of the narration and redrawn stills."""
    path = studio / "storyboard.json"
    board = json.loads(path.read_text(encoding="utf-8"))
    for scene in board["cenas"]:
        for old, new in changes.items():
            scene["texto"] = re.sub(rf"\b{re.escape(old)}\b", new, scene["texto"])
    path.write_text(json.dumps(board, ensure_ascii=False, indent=1), encoding="utf-8")
    for image in sorted(stills.glob("cena_*.png")) if stills.is_dir() else []:
        if not (studio / image.name).is_file():
            raise ValueError(f"no such scene: {image.name}")
        shutil.copyfile(image, studio / image.name)


def redraw(studio: Path, out: Path, scene_id: int, instruction: str, options: int = 4) -> None:
    """Ask the local FLUX.2 klein to edit one still. Nothing is replaced: a person picks one."""
    source = still(studio, scene_id).read_bytes()
    out.mkdir(parents=True, exist_ok=True)
    for seed in range(1, options + 1):
        mark = f"biblr{seed}boundary"
        extra = f'<sd_cpp_extra_args>{json.dumps({"seed": 9000 + seed})}</sd_cpp_extra_args>'
        parts = [("prompt", instruction + extra), ("size", "1024x576"), ("n", "1"), ("output_format", "png")]
        body = b"".join(f'--{mark}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in parts)
        body += (f'--{mark}\r\nContent-Disposition: form-data; name="image[]"; filename="s.png"\r\n'
                 "Content-Type: image/png\r\n\r\n").encode() + source + f"\r\n--{mark}--\r\n".encode()
        request = urllib.request.Request("http://127.0.0.1:7860/v1/images/edits", body,
                                         {"Content-Type": f"multipart/form-data; boundary={mark}"})
        with urllib.request.urlopen(request, timeout=3000) as reply:
            picture = base64.b64decode(json.load(reply)["data"][0]["b64_json"])
        (out / f"cena_{scene_id:03}-opcao-{seed}.png").write_bytes(picture)
        print(f"opcao {seed} pronta", flush=True)


def make_plan(studio: Path, total: float, ask=ask_llm) -> dict:
    board = json.loads((studio / "storyboard.json").read_text(encoding="utf-8"))
    spans = timing(board["cenas"], cues((studio / "legendas.srt").read_text(encoding="utf-8")), total)
    scenes = []
    for scene, (start, end) in zip(board["cenas"], spans):
        frames = split(end - start)
        move, origin = motion(scene, len(frames), ask)
        scenes.append({
            "id": scene["id"], "texto": scene["texto"], "inicio": round(start, 3), "fim": round(end, 3),
            "quadros": frames, "movimento": move, "origem_movimento": origin,
            "prompts": [prompt(scene, move, part) for part in range(len(frames))],
            "semente": int(scene.get("seed", 42)),
            "imagem_sha256": hashlib.sha256(still(studio, scene["id"]).read_bytes()).hexdigest()})
        print(f"cena {scene['id']}: {end - start:.1f}s, {len(scenes[-1]['quadros'])} clipe(s), {origin}", flush=True)
    return {"schema": "biblr.render-plan.v2", "titulo": board["titulo"], "cenas": scenes}


def describe(plan: dict) -> str:
    clips = sum(len(scene["quadros"]) for scene in plan["cenas"])
    frames = sum(sum(scene["quadros"]) for scene in plan["cenas"])
    lines = [f"# {plan['titulo']} · plano de movimento", "",
             f"{plan['cenas'][-1]['fim']:.0f} segundos, {clips} clipes, cerca de {frames / MAX_FRAMES * 52 / 60:.0f} horas de GPU grátis.", ""]
    for scene in plan["cenas"]:
        lines += [f"## Cena {scene['id']} · {scene['fim'] - scene['inicio']:.1f} s · {len(scene['quadros'])} clipe(s)", "",
                  scene["texto"], "", *[f"- Clipe {n}: {text}" for n, text in enumerate(scene['movimento']['acoes'], 1)], f"- Parado: {scene['movimento']['parado']}",
                  f"- Fundo: {scene['movimento']['fundo']}", ""]
    return "\n".join(lines)


def pick(plan: dict, wanted: str) -> list[dict]:
    ids = [int(part) for part in wanted.split(",")] if wanted else [scene["id"] for scene in plan["cenas"]]
    known = {scene["id"]: scene for scene in plan["cenas"]}
    if len(set(ids)) != len(ids) or set(ids) - set(known):
        raise ValueError("unknown or repeated scene")
    return [known[number] for number in sorted(ids)]


def clip_name(scene: dict, part: int) -> str:
    return f"cena-{scene['id']:03}-{part + 1}"


def make_jobs(studio: Path, scenes: list[dict]) -> list[dict]:
    from labs.mvp4.animate_kaggle import job

    jobs = []
    for scene in scenes:
        image = still(studio, scene["id"])
        if hashlib.sha256(image.read_bytes()).hexdigest() != scene["imagem_sha256"]:
            raise ValueError(f"the still of scene {scene['id']} changed after the plan")
        for part, frames in enumerate(scene["quadros"]):
            jobs.append(job(clip_name(scene, part), scene["prompts"][part], frames, scene["semente"] + part,
                            None if part else image, scene["imagem_sha256"]))
    if len(jobs) > MAX_CLIPS:
        raise ValueError(f"{len(jobs)} clips asked; the limit per run is {MAX_CLIPS}")
    return jobs


def _gray(path: Path):
    import numpy

    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vf",
         "scale=1024:576:force_original_aspect_ratio=increase,crop=1024:576,format=gray", "-f", "rawvideo", "-"],
        capture_output=True, check=True, timeout=300).stdout
    return numpy.frombuffer(raw, numpy.uint8).reshape(-1, 576, 1024).astype("float32")


def _detail(picture) -> float:
    p = picture
    return float((-4 * p[1:-1, 1:-1] + p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]).var())


def inspect(clip: Path, image: Path, frames: int) -> dict:
    """What a machine can measure. Faces, hands and emotion stay with the Founder."""
    import numpy

    video, original = _gray(clip), _detail(_gray(image)[0])
    sharp = min(_detail(video[i]) for i in range(0, len(video), max(1, len(video) // 8))) / max(original, 1e-6)
    moved = float(numpy.mean([numpy.abs(video[i + 1] - video[i]).mean() for i in range(len(video) - 1)]))
    problems = [name for name, bad in (
        ("fosco", sharp < SHARP_MIN), ("parado", moved < MOTION_MIN), ("incompleto", len(video) != frames)) if bad]
    return {"nitidez": round(sharp, 2), "movimento": round(moved, 2), "quadros": len(video),
            "resultado": "REVISAR" if problems else "PASS", "problemas": problems}


def assemble(studio: Path, scenes: list[dict], clips: Path, target: Path) -> None:
    missing = [clip_name(s, p) for s in scenes for p in range(len(s["quadros"])) if not (clips / f"{clip_name(s, p)}.mp4").is_file()]
    if missing:
        raise ValueError("missing clips: " + ", ".join(missing))
    words = cues((studio / "legendas.srt").read_text(encoding="utf-8"))
    board = json.loads((studio / "storyboard.json").read_text(encoding="utf-8"))["cenas"]
    spans = dict(zip([s["id"] for s in board], timing(board, words, seconds(narration(studio)))))
    scenes = [scene | {"inicio": spans[scene["id"]][0], "fim": spans[scene["id"]][1]} for scene in scenes]
    inputs, parts, joined, lines, clock, index = [], [], "", [], 0.0, 0
    for n, scene in enumerate(scenes):
        length, pieces = scene["fim"] - scene["inicio"], ""
        slow = max(1.0, length * FPS / (sum(scene["quadros"]) - len(scene["quadros"]) + 1))
        if slow > SLOWEST:
            raise ValueError(f"scene {scene['id']} needs a longer clip for this narration")
        for part in range(len(scene["quadros"])):
            inputs += ["-i", str((clips / f"{clip_name(scene, part)}.mp4").resolve())]
            # a continuation begins with the frame its previous clip ended on
            first = 1 if part else 0
            # in-between frames, instead of repeated ones, keep a slowed clip smooth
            smooth = f"setpts={slow:.4f}*PTS,minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1," if slow > 1.02 else ""
            parts.append(f"[{index}:v]trim=start_frame={first},setpts=PTS-STARTPTS,{smooth}scale=1964:1080:flags=lanczos,"
                         f"crop=1920:1080,unsharp=5:5:0.5:3:3:0,fps={FPS},setsar=1[c{index}]")
            pieces += f"[c{index}]"
            index += 1
        parts.append(f"{pieces}concat=n={len(scene['quadros'])}:v=1:a=0,"
                     f"tpad=stop_mode=clone:stop_duration=1,trim=duration={length:.3f},setpts=PTS-STARTPTS[v{n}]")
        lines += [(clock + a - scene["inicio"], clock + b - scene["inicio"] - .05, text)
                  for a, b, text in tidy(words) if a >= scene["inicio"] - .01 and b <= scene["fim"] + .01]
        clock += length
    voice = len(inputs) // 2
    inputs += ["-i", str(narration(studio).resolve())]
    parts.append(f"[{voice}:a]asplit={len(scenes)}" + "".join(f"[s{n}]" for n in range(len(scenes))))
    for n, scene in enumerate(scenes):
        parts.append(f"[s{n}]atrim=start={scene['inicio']:.3f}:end={scene['fim']:.3f},asetpts=PTS-STARTPTS[a{n}]")
        joined += f"[v{n}][a{n}]"
    parts.append(f"{joined}concat=n={len(scenes)}:v=1:a=1[vj][aj]")
    parts.append(f"[vj]tpad=stop_mode=clone:stop_duration={TAIL}[v];[aj]apad=pad_dur={TAIL}[a]")
    clock += TAIL
    subtitles = target.resolve().with_suffix(".ass")
    subtitles.write_text(ass(lines), encoding="utf-8")
    parts.append(f"[v]ass={subtitles.name},fade=t=in:d=0.4,fade=t=out:st={clock - .6:.3f}:d=0.6,format=yuv420p[vo]")
    parts.append(f"[a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[ao]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(parts), "-map", "[vo]", "-map", "[ao]",
                    "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", str(target.resolve())], cwd=subtitles.parent, check=True, timeout=3000)
    subtitles.unlink()


def seconds(path: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                capture_output=True, text=True, check=True, timeout=60).stdout)


def generate(studio: Path, plan: dict, out: Path, wanted: str, send=None) -> int:
    from labs.mvp4 import animate_kaggle

    if send is None:
        if not os.environ.get("KAGGLE_API_TOKEN", "").strip():
            print("BLOCKED: KAGGLE_API_TOKEN is missing")
            return 2
        send = animate_kaggle.run
    scenes = pick(plan, wanted)
    jobs = make_jobs(studio, scenes)
    limit = min(5 * 3600, 1800 + 4200 * len(jobs))
    ready = send(jobs, f"render-{os.environ.get('GITHUB_RUN_ID', 'local')}", out, limit)
    report = []
    for scene in scenes:
        for part, frames in enumerate(scene["quadros"]):
            name = clip_name(scene, part)
            result = inspect(out / f"{name}.mp4", still(studio, scene["id"]), frames) if name in ready else {"resultado": "AUSENTE"}
            report.append({"clipe": name, "cena": scene["id"]} | result)
            print(report[-1], flush=True)
    (out / "qualidade.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    complete = [s for s in scenes if all(clip_name(s, p) in ready for p in range(len(s["quadros"])))]
    if complete:
        assemble(studio, complete, out, out / "previa.mp4")
    return 0 if len(complete) == len(scenes) else 1


def main(argv: list[str]) -> int:
    stage, studio = argv[0], Path(argv[1])
    if stage == "ajustar":
        adjust(studio, json.loads(argv[2]), Path(argv[3]))
        return 0
    if stage == "imagem":
        redraw(studio, Path(argv[2]), int(argv[3]), argv[4])
        return 0
    if stage == "voz" and os.environ.get("VOZ_ID"):
        if not os.environ.get("ELEVENLABS_API_KEY", "").strip():
            print("BLOCKED: ELEVENLABS_API_KEY is missing")
            return 2
        narrate_eleven(studio, Path(argv[2]), os.environ["VOZ_ID"])
        return 0
    if stage == "voz":
        narrate(studio, Path(argv[2]), Path(argv[3]).resolve())
        return 0
    if stage == "plano":
        out = Path(argv[2])
        out.mkdir(parents=True, exist_ok=True)
        plan = make_plan(studio, seconds(narration(studio)))
        (out / "plano.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
        (out / "plano.md").write_text(describe(plan), encoding="utf-8")
        return 0
    plan = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
    if plan.get("schema") not in ("biblr.render-plan.v1", "biblr.render-plan.v2"):
        raise ValueError("unknown plan")
    if stage == "gerar":
        return generate(studio, plan, Path(argv[3]), argv[4])
    if stage == "montar":
        assemble(studio, pick(plan, argv[5] if len(argv) > 5 else ""), Path(argv[3]), Path(argv[4]))
        return 0
    raise ValueError(f"unknown stage: {stage}")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
