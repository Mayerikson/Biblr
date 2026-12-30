"""MVP 7, etapa 1: fecha um vídeo Atlas com voz, trilha e legenda no tempo da fala.

    python scripts/mvp7_final.py tudo PASTA            # voz, cenas, som, montagem e dossiê
    python scripts/mvp7_final.py falas|voz|cenas|som|montar PASTA

`falas` cria os arquivos da voz VoxCPM2 em PASTA/falas; pode rodar em outra máquina (labs/mvp7). Sem eles, `voz` os cria.

PASTA segue docs/mvp3/evidence/g0-atlas/README.md (geo/ e f/) e guarda a amostra da voz do canal.
Roda no computador, sem chave, sem GPU e sem custo. Não publica nada. A nota do vídeo é do Founder.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

PLAN = ROOT / "docs/mvp7/etapa1/plano.json"
RATE = 48000


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scene_file(plan: dict, number: int) -> Path:
    base = ROOT / plan["cenas_dir"]
    return base / ("s07-visual/cena-1.json" if number == 1 else f"s08-video/cena-{number}.json")


def place(scene: dict, lengths: list[float], limit: float) -> list[tuple[float, float]]:
    """Início e fim de cada fala na cena. Recusa fala que atropela a próxima ou passa do fim."""
    rows, clock = [], 0.0
    for line, seconds in zip(scene["falas"], lengths, strict=True):
        start = line["em"] if "em" in line else clock + line["apos"]
        if start < clock - 1e-9:
            raise ValueError(f"cena {scene['id']}: uma fala atropela a outra")
        clock = start + seconds
        rows.append((start, clock))
    if clock > limit - .1:
        raise ValueError(f"cena {scene['id']}: a fala termina em {clock:.2f} s e a cena em {limit:.2f} s")
    return rows


def cues(scene: dict, spans: list[tuple[float, float]], limit: float) -> list[list]:
    """Legenda no tempo da fala: entra com ela e fica até .4 s depois, sem cobrir a seguinte."""
    blocks = scene.get("legenda") or [[line["texto"], i, i] for i, line in enumerate(scene["falas"])]
    out = []
    for n, (text, first, last) in enumerate(blocks):
        end = spans[last][1] + .4
        if n + 1 < len(blocks):
            end = min(end, spans[blocks[n + 1][1]][0])
        out.append([round(spans[first][0] * 1000), round(min(end, limit) * 1000), text])
    return out


def reference(plan: dict, folder: Path) -> Path:
    """Amostra da voz do canal. É sintética, criada por descrição, e fica fora do repositório público."""
    path = folder / plan["voz"]["referencia"]
    if not path.is_file() or sha(path) != plan["voz"]["referencia_sha256"]:
        raise ValueError(f"falta {path.name}, a amostra da voz do canal, ou o arquivo mudou")
    return path


def take(plan: dict, scene: dict, n: int) -> str:
    """Nome do arquivo de uma fala; a letra é a tomada escolhida na escuta."""
    line = f"{scene['id']}-{n}"
    return line + plan["voz"].get("escolhidas", {}).get(line, "a") + ".wav"


def stage_lines(plan: dict, folder: Path, only_missing: bool = False) -> int:
    """Gera cada fala com o VoxCPM2, em uma ou mais tomadas. Processador comum, sem chave."""
    source, target = reference(plan, folder), folder / "falas"
    target.mkdir(parents=True, exist_ok=True)
    jobs = [(scene, n, line, letter) for scene in plan["cenas"] for n, line in enumerate(scene["falas"])
            if "da_amostra" not in line for letter in "abc"[:plan["voz"]["tomadas"]]]
    if only_missing:
        jobs = [(scene, n, line, letter) for scene, n, line, letter in jobs
                if take(plan, scene, n).endswith(f"{letter}.wav") and not (target / take(plan, scene, n)).is_file()]
    if not jobs:
        return 0
    import soundfile
    import torch
    from voxcpm import VoxCPM
    model = VoxCPM.from_pretrained(plan["voz"]["modelo"], load_denoiser=False, optimize=False, device="cpu")
    for scene, n, line, letter in jobs:
        torch.manual_seed(plan["voz"]["semente"] + ord(letter))
        audio = model.generate(text=line.get("diz", line["texto"]), reference_wav_path=str(source), cfg_value=2.0, inference_timesteps=10)
        soundfile.write(target / f"{scene['id']}-{n}{letter}.wav", audio, model.tts_model.sample_rate)
        print(f"fala {scene['id']}-{n}{letter}: {len(audio) / model.tts_model.sample_rate:.2f} s", flush=True)
    return len(jobs)


def stage_voice(plan: dict, folder: Path) -> dict:
    import numpy as np
    import soundfile
    import mvp3_atlas as atlas
    stage_lines(plan, folder, only_missing=True)
    clock, track, rows = 0.0, [], []
    for scene in plan["cenas"]:
        base = atlas.load(scene_file(plan, scene["id"]))
        limit, sounds = base["cena_s"], []
        for n, line in enumerate(scene["falas"]):
            cut = line.get("da_amostra")  # frase que o Founder já ouviu e aprovou na amostra da voz
            audio, rate = soundfile.read(reference(plan, folder) if cut else folder / "falas" / take(plan, scene, n))
            if cut:
                audio = audio[round(cut[0] * rate):round(cut[1] * rate)]
            if rate != RATE or audio.ndim != 1:
                raise ValueError("a fala precisa ser mono e ter 48 kHz")
            loud = np.flatnonzero(np.abs(audio) > .01 * np.abs(audio).max() + .004)
            audio = audio[max(0, loud[0] - rate // 40):loud[-1] + rate // 12]
            audio *= 10 ** (-19 / 20) / np.sqrt((audio ** 2).mean())
            edge = int(RATE * .012)
            audio[:edge] *= np.linspace(0, 1, edge)
            audio[-edge:] *= np.linspace(1, 0, edge)
            sounds.append(audio)
        spans = place(scene, [len(s) / RATE for s in sounds], limit)
        track += [(clock + start, sound) for (start, _), sound in zip(spans, sounds)]
        rows.append({"id": scene["id"], "inicio_s": round(clock, 3), "cena_s": limit, "falas_s": [[round(a, 3), round(b, 3)] for a, b in spans],
                     "legenda": cues(scene, spans, limit)})
        clock += limit
    total = clock + plan["final_s"]
    voice = np.zeros(round(total * RATE))
    for at, sound in track:
        i = round(at * RATE)
        voice[i:i + len(sound)] += sound
    np.save(folder / "out/voz.npy", voice.astype(np.float32))
    report = {"duracao_s": round(total, 3), "fala_s": round(sum(len(s) for _, s in track) / RATE, 2), "cenas": rows}
    (folder / "out/tempos.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return {k: report[k] for k in ("duracao_s", "fala_s")}


def stage_scenes(plan: dict, folder: Path) -> list[dict]:
    """Redesenha as cenas aprovadas mudando só o tempo da legenda e das etiquetas que dependem dela."""
    import mvp3_atlas as atlas
    times, done = json.loads((folder / "out/tempos.json").read_text(encoding="utf-8")), []
    for row in times["cenas"]:
        test = json.loads(scene_file(plan, row["id"]).read_text(encoding="utf-8"))
        test["legenda"] = row["legenda"]
        scene = atlas.join(atlas.story.load(ROOT / test["manifesto"]["arquivo"]), test)
        errors = atlas.check(scene)
        if errors:
            raise ValueError(f"cena {row['id']}: " + "; ".join(errors[:3]))
        scene["quadros"] = round(scene["cena_s"] * scene["video"]["fps"])  # sem a cauda de teste da cena 1
        done.append(atlas.clip(atlas.Atlas(scene, folder.resolve()), folder / f"out/final-{row['id']}.mp4"))
        print(f"cena {row['id']}: {done[-1]['quadros']} quadros em {done[-1]['segundos_de_render']} s", flush=True)
    return done


def stage_sound(plan: dict, folder: Path) -> dict:
    import numpy as np
    from vbp import score
    times = json.loads((folder / "out/tempos.json").read_text(encoding="utf-8"))
    parts = [{"inicio": row["inicio_s"], "fim": row["inicio_s"] + row["cena_s"], "clima": scene["clima"], "pedras": scene.get("pedras_s", [])}
             for row, scene in zip(times["cenas"], plan["cenas"], strict=True)]
    parts[-1]["fim"] = times["duracao_s"]
    voice = np.load(folder / "out/voz.npy").astype(np.float64)
    music = score.compose(parts, len(voice) / RATE)
    sound = score.mix(voice, music["musica"] * .36, music["ambiente"] * .8)
    raw = folder / "out/mix.f32"
    sound.astype("<f4").tofile(raw)
    take = ["ffmpeg", "-hide_banner", "-nostats", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", str(raw)]
    goal = "loudnorm=I=-15:TP=-1.5:LRA=11"
    first = subprocess.run([*take, "-af", goal + ":print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    m = json.loads(first[first.rindex("{"):first.rindex("}") + 1])
    subprocess.run([*take, "-af", f"{goal}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
                    f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true", "-ar", str(RATE), "-c:a", "pcm_s24le",
                    str(folder / "out/mix.wav")], capture_output=True, check=True)
    raw.unlink()
    return {"lufs_antes": m["input_i"], "alvo_lufs": -15}


def stage_edit(plan: dict, folder: Path, name: str) -> Path:
    out = folder / "out"
    clips = [out / f"final-{s['id']}.mp4" for s in plan["cenas"]]
    listing = out / "final.txt"
    listing.write_text("".join(f"file {c.name}\n" for c in clips), encoding="utf-8")
    total = json.loads((out / "tempos.json").read_text(encoding="utf-8"))["duracao_s"]
    target, part = out / f"{name}.mp4", out / f"{name}.part.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-i", str(listing), "-i", str(out / "mix.wav"), "-vf",
                    f"tpad=stop_mode=clone:stop_duration={plan['final_s']},fade=t=out:st={total - .9:.3f}:d=0.9", "-map", "0:v", "-map", "1:a",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(part)], check=True)
    part.replace(target)
    return target


def srt(times: dict) -> str:
    from vbp.media import _fmt_ts
    rows = [(row["inicio_s"] + a / 1000, row["inicio_s"] + b / 1000, text) for row in times["cenas"] for a, b, text in row["legenda"]]
    return "\n".join(f"{n}\n{_fmt_ts(a)} --> {_fmt_ts(b)}\n{text}\n" for n, (a, b, text) in enumerate(rows, 1))


def dossier(plan: dict, plan_file: Path, folder: Path, video: Path) -> dict:
    """Prova de autoria: o que entrou, com que licença, quando e qual é o arquivo final."""
    times = json.loads((folder / "out/tempos.json").read_text(encoding="utf-8"))
    video.with_suffix(".srt").write_text(srt(times), encoding="utf-8")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    data = {"schema": "biblr.dossie.v1", "titulo": plan["titulo"], "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "commit_base": commit, "video": {"arquivo": video.name, "sha256": sha(video), "bytes": video.stat().st_size, "duracao_s": times["duracao_s"]},
            "plano_sha256": sha(plan_file), "cenas_sha256": {str(s["id"]): sha(scene_file(plan, s["id"])) for s in plan["cenas"]},
            "voz": {**{k: plan["voz"][k] for k in ("modelo", "licenca", "descricao", "referencia_sha256")}, "pessoa_clonada": False},
            "trilha": {"origem": "composta por vbp/score.py", "terceiros": False}, "imagem": "desenhada por scripts/mvp3_atlas.py",
            "terceiros": ["Natural Earth, domínio público", "IM Fell e Alegreya Sans, OFL", "Pleiades, CC BY 3.0: citar na descrição"],
            "custo_brl": 0, "publicado": False, "nota_do_founder": None}
    video.with_suffix(".dossie.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("etapa", choices=("tudo", "falas", "voz", "cenas", "som", "montar"))
    parser.add_argument("pasta", type=Path)
    parser.add_argument("--plano", type=Path, default=PLAN)
    parser.add_argument("--nome", default="abraao-final")
    args = parser.parse_args()
    plan = json.loads(args.plano.read_text(encoding="utf-8"))
    (args.pasta / "out").mkdir(parents=True, exist_ok=True)
    if args.etapa == "falas":
        print(stage_lines(plan, args.pasta))
    if args.etapa in ("tudo", "voz"):
        print(json.dumps(stage_voice(plan, args.pasta)))
    if args.etapa in ("tudo", "cenas"):
        stage_scenes(plan, args.pasta)
    if args.etapa in ("tudo", "som"):
        print(json.dumps(stage_sound(plan, args.pasta)))
    if args.etapa in ("tudo", "montar"):
        print(json.dumps(dossier(plan, args.plano, args.pasta, stage_edit(plan, args.pasta, args.nome)), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
