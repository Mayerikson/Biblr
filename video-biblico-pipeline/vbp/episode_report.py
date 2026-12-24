"""Per-episode report: technical quality, cost, provenance and performance.

Everything here is measured or read from existing records. Artistic value,
commercial rights and audience results are never inferred.
"""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from . import approval
from .art_review import review_storyboard
from .asset_registry import validate_registry
from .assets import Manifest
from .audio_analysis import measure_loudness
from .continuity_audit import ContinuityAuditError, audit_storyboard_characters
from .ptbr import missing_accents
from .state import sha256_file

SCHEMA = "biblr.episode-report.v1"
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp")


def _words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def _scan(video: Path) -> dict:
    """One full decode that also looks for black, frozen and silent stretches."""
    proc = subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-v", "info", "-xerror", "-i", str(video),
         "-map", "0:v:0", "-map", "0:a:0", "-vf", "blackdetect=d=0.5,freezedetect=n=-60dB:d=2",
         "-af", "silencedetect=n=-50dB:d=2.5", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    return {"decoded": proc.returncode == 0,
            "black": len(re.findall(r"black_start:", proc.stderr)),
            "frozen": len(re.findall(r"freeze_start:", proc.stderr)),
            "silent": len(re.findall(r"silence_start:", proc.stderr))}


def _streams(video: Path) -> dict:
    data = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration,width,height",
         "-of", "json", str(video)], capture_output=True, text=True, timeout=60, check=True).stdout)
    return {s["codec_type"]: s for s in data["streams"]}


def _loudness(video: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="biblr-report-") as folder:
        wav = Path(folder) / "audio.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(video), "-map", "0:a:0",
                        "-t", "46", str(wav)], check=True, capture_output=True, timeout=300)
        return measure_loudness(wav)


def quality(ep_dir: Path, board: dict, cfg) -> list[dict]:
    checks: list[dict] = []

    def add(name: str, status: str, detail: str = "") -> None:
        checks.append({"criterio": name, "status": status, "detalhe": detail})

    video = ep_dir / "video.mp4"
    streams, scan = _streams(video), _scan(video)
    add("decodificacao_integral", "PASS" if scan["decoded"] else "FAIL")
    durations = [float(streams[k]["duration"]) for k in ("video", "audio")]
    gap = abs(durations[0] - durations[1])
    add("sincronizacao_audio_video", "PASS" if gap <= .1 else "FAIL", f"diferença de {gap:.3f} s")
    target = float(cfg.get_path("video.duracao_alvo_min", 12)) * 60
    tolerance = float(cfg.get_path("roteiro.tolerancia_palavras", .35))
    add("duracao", "PASS" if abs(durations[0] - target) <= target * tolerance else "WARN",
        f"{durations[0]:.1f} s; alvo {target:.0f} s ± {tolerance:.0%}")
    add("quadros_pretos", "WARN" if scan["black"] else "PASS", f"{scan['black']} trecho(s)")
    add("imagem_congelada", "WARN" if scan["frozen"] else "PASS", f"{scan['frozen']} trecho(s) acima de 2 s")
    add("silencio_longo", "WARN" if scan["silent"] else "PASS", f"{scan['silent']} trecho(s) acima de 2,5 s")

    loud = _loudness(video)
    if loud["status"] == "MEASURED":
        ok = -19 <= loud["integrated_lufs"] <= -13 and loud["true_peak_dbtp"] <= -.5
        add("volume", "PASS" if ok else "WARN",
            f"{loud['integrated_lufs']} LUFS; pico {loud['true_peak_dbtp']} dBTP (primeiros 46 s)")
    else:
        add("volume", "NOT_ASSESSED", "sem medida válida")

    spoken = " ".join(scene["texto"] for scene in board["cenas"])
    subtitles = "\n".join(
        line for line in (ep_dir / "legendas.srt").read_text(encoding="utf-8").splitlines()
        if line and not line.isdigit() and "-->" not in line)
    same = _words(subtitles) == _words(spoken)
    if "asr_subtitles_sha256" in board:
        add("legendas_iguais_ao_roteiro", "PASS" if same else "WARN", "legendas transcritas do áudio")
    else:
        add("legendas_iguais_ao_roteiro", "PASS" if same else "FAIL")
    unaccented = missing_accents(subtitles)
    add("acentuacao", "WARN" if unaccented else "PASS", ", ".join(unaccented))

    provider = cfg.get_path("imagens.provedor", "placeholder")
    drawn = [s for s in board["cenas"] if not any(
        k in s for k in ("native_clip", "layered_motion", "character_motion"))]
    if provider == "placeholder" and drawn:
        add("imagens_reais", "FAIL", f"{len(drawn)} cena(s) com imagem provisória de teste")
    elif drawn:
        add("imagens_reais", "PASS")
    voice = cfg.get_path("narracao.provedor", "silencio")
    add("narracao_real", "FAIL" if voice == "silencio" else "PASS",
        "áudio de teste, sem voz" if voice == "silencio" else voice)
    looks = {}
    for scene in drawn:
        sidecar = ep_dir / "imagens" / f"cena_{scene['id']:03d}.png.json"
        found = json.loads(sidecar.read_text(encoding="utf-8")).get("inspecao") if sidecar.is_file() else None
        looks[scene["id"]] = found if isinstance(found, dict) else {"status": "NOT_RUN"}
    broken = [f"cena {i}: {', '.join(v['problemas'])}" for i, v in looks.items() if v["status"] == "FAIL"]
    unseen = [i for i, v in looks.items() if v["status"] == "NOT_RUN"]
    add("inspecao_dos_quadros", "FAIL" if broken else "NOT_RUN" if unseen else "PASS",
        "; ".join(broken) or (f"{len(unseen)} quadro(s) sem inspeção" if unseen else
                              f"{len(looks)} quadros conferidos por modelo local"))
    try:
        from PIL import Image
        from .thumbnail import fingerprint, similar
        prints = {}
        for scene in drawn:
            path = next((p for ext in IMAGE_EXT if (p := ep_dir / "imagens" / f"cena_{scene['id']:03d}{ext}").is_file()), None)
            if path:
                with Image.open(path) as image:
                    prints[scene["id"]] = fingerprint(image)
        ids = list(prints)
        pairs = [(a, b) for i, a in enumerate(ids) for b in ids[i + 1:] if similar(prints[a], prints[b])]
        add("variedade_visual", "WARN" if pairs else "PASS",
            f"cenas parecidas: {pairs[:8]}" if pairs else f"{len(prints)} imagens distintas")
    except ImportError:
        add("variedade_visual", "NOT_ASSESSED", "Pillow ausente")

    explain = ep_dir / "thumbnail.png.explain.json"
    if explain.is_file():
        chosen = json.loads(explain.read_text(encoding="utf-8"))["candidatas"][0]
        ratio = chosen["contrast_ratio"]
        add("thumbnail_legivel", "NOT_ASSESSED" if ratio is None else
            "PASS" if ratio >= 4.5 and chosen["font_size"] >= 60 else "WARN",
            f"contraste {ratio}:1; fonte {chosen['font_size']} px")
    else:
        add("thumbnail_legivel", "NOT_ASSESSED")
    findings = review_storyboard(board)
    add("triagem_do_storyboard", "WARN" if findings else "PASS",
        "; ".join(sorted({f"{f['criterio']} {f['cenas']}" for f in findings}))[:600])
    try:
        state = audit_storyboard_characters(board)["status"]
    except ContinuityAuditError:
        state = "NOT_ASSESSED"
    add("continuidade_declarada", {"DECLARATIONS_CONSISTENT": "PASS", "REVIEW_REQUIRED": "WARN"}.get(
        state, "NOT_ASSESSED"), "compara fichas, não os pixels")
    add("avaliacao_artistica", "NOT_ASSESSED", "exige pessoa")
    add("direitos_comerciais", "NOT_ASSESSED", "exige conferência humana")
    return checks


def provenance(ep_dir: Path) -> dict:
    """Origin of each media file actually used, with gaps made explicit."""
    registered = {}
    registry = ep_dir / "assets_registry.json"
    if registry.is_file():
        registered = {a.get("file"): a for a in json.loads(registry.read_text(encoding="utf-8"))["assets"]}
    rows = []
    for folder in ("imagens", "audio"):
        for entry in Manifest(ep_dir / folder).data.values() if (ep_dir / folder).is_dir() else ():
            name = f"{folder}/{entry['arquivo']}"
            path = ep_dir / name
            sidecar_path = path.with_suffix(path.suffix + ".json")
            sidecar = json.loads(sidecar_path.read_text(encoding="utf-8")) if sidecar_path.is_file() else {}
            asset = registered.get(name, {})
            rows.append({
                "arquivo": name, "sha256": sha256_file(path) if path.is_file() else None,
                "integro": path.is_file() and sha256_file(path) == entry["arquivo_hash"],
                "origem": sidecar.get("provider") or asset.get("generated_by") or asset.get("source_url")
                or ("motor_teste" if entry["gerado"] else "NAO_REGISTRADA"),
                "modelo": sidecar.get("model") or asset.get("model") or None,
                "licenca": sidecar.get("license") or asset.get("license") or "NAO_REGISTRADA"})
    rows += [{"arquivo": name, "sha256": a.get("sha256"), "integro": (ep_dir / name).is_file()
              and sha256_file(ep_dir / name) == a.get("sha256"),
              "origem": a.get("generated_by") or a.get("source_url"), "modelo": a.get("model") or None,
              "licenca": a.get("license")} for name, a in registered.items() if str(name).startswith("videos/")]
    issues = validate_registry(ep_dir)[1] if registered else []
    gaps = sum(r["licenca"] == "NAO_REGISTRADA" or r["origem"] == "NAO_REGISTRADA" for r in rows)
    broken = sum(not r["integro"] for r in rows)
    return {"status": "FAIL" if broken else "WARN" if gaps or issues else "PASS",
            "arquivos": rows, "sem_licenca_ou_origem": gaps, "alterados": broken, "registro": issues}


def activity(ep_id: str, runs_dir: Path, current: dict | None) -> dict:
    """Time, failures and estimated spend over every run of this episode."""
    summaries = {}
    for path in sorted(runs_dir.glob("*/run_summary.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        summaries[data.get("run_id")] = data
    if current:
        summaries[current["run_id"]] = current
    stages: dict[str, dict] = {}
    totals = {"llm_calls": 0, "tokens_est": 0, "cost_brl_est": 0.0, "retries": 0}
    runs = shared = 0
    for data in summaries.values():
        rows = [s for s in data.get("stages", []) if s.get("episode") == ep_id]
        if not rows:
            continue
        runs += 1
        if any(s.get("episode") != ep_id for s in data["stages"]):
            shared += 1  # metrics of a shared run cannot be split fairly
        else:
            for key in totals:
                totals[key] += data.get("metrics", {}).get(key, 0) or 0
        for s in rows:
            row = stages.setdefault(s["stage"], {"segundos": 0.0, "execucoes": 0, "falhas": 0, "bloqueios": 0})
            row["segundos"] = round(row["segundos"] + s.get("duration_ms", 0) / 1000, 2)
            row["execucoes"] += s["status"] == "PASS"
            row["falhas"] += s["status"] == "FAIL"
            row["bloqueios"] += s["status"] == "BLOCKED"
    return {"execucoes": runs, "etapas": stages, "llm": totals, "execucoes_compartilhadas": shared}


def build(ep_id: str, ep_dir: Path, cfg, state, current: dict | None = None) -> dict:
    started = time.monotonic()
    board = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))
    from . import gpu_queue
    if gpu_queue.enabled(cfg):
        board = gpu_queue.overlay(board, ep_dir)
    checks = quality(ep_dir, board, cfg)
    origin = provenance(ep_dir)
    work = activity(ep_id, cfg.workspace / "runs", current)
    with state.conn() as conn:
        decisions = [r["decision"] for r in conn.execute(
            "SELECT decision FROM approvals WHERE episode_id = ? ORDER BY id", (ep_id,))]
    tts_usd = 0.0
    for path in (ep_dir / "audio").glob("cena_*.json"):
        tts_usd += float(json.loads(path.read_text(encoding="utf-8")).get("estimated_cost_usd") or 0)
    calls = 0
    usage = ep_dir / "cloudflare-image-usage.json"
    if usage.is_file():
        calls = int(json.loads(usage.read_text(encoding="utf-8")).get("calls", 0))
    seconds = sum(s["segundos"] for s in work["etapas"].values())
    duration = float(_streams(ep_dir / "video.mp4")["video"]["duration"])
    failed = [c["criterio"] for c in checks if c["status"] == "FAIL"]
    if origin["status"] == "FAIL":
        failed.append("procedencia")
    return {
        "schema": SCHEMA, "episodio": ep_id, "titulo": board.get("titulo"),
        "gerado_em": datetime.now(timezone.utc).isoformat(),
        "video_sha256": sha256_file(ep_dir / "video.mp4"),
        "conteudo_sha256": approval.content_hash(ep_dir),
        "status": "FAIL" if failed else "READY_FOR_HUMAN_REVIEW",
        "falhas_criticas": failed, "qualidade": checks, "procedencia": origin,
        "custos": {"llm_brl_estimado": round(work["llm"]["cost_brl_est"], 4),
                   "tts_usd_estimado": round(tts_usd, 6), "imagens_chamadas_remotas": calls,
                   "custo_confirmado": None,
                   "nota": "estimativas locais; confira o painel de cada provedor"},
        "desempenho": {"segundos_de_processamento": round(seconds, 2), "duracao_video_s": round(duration, 2),
                       "processamento_por_segundo_de_video": round(seconds / duration, 2),
                       "aprovacoes": decisions.count("APROVADO"), "ajustes_pedidos": len(decisions) - decisions.count("APROVADO"),
                       "segundos_do_relatorio": round(time.monotonic() - started, 2), **work},
        "publicacao_autorizada": False,
    }


def to_markdown(r: dict) -> str:
    c, d = r["custos"], r["desempenho"]
    cell = lambda text: str(text).replace("|", "/").replace("\n", " ")
    lines = [f"# Relatório {r['episodio']}: {r['titulo']}", "", f"**Situação:** {r['status']}"]
    if r["falhas_criticas"]:
        lines.append(f"**Falhas críticas:** {', '.join(r['falhas_criticas'])}")
    lines += ["", "## Qualidade", "", "| Critério | Situação | Detalhe |", "|---|---|---|"]
    lines += [f"| {q['criterio']} | {q['status']} | {cell(q['detalhe'])} |" for q in r["qualidade"]]
    lines += ["", "## Custos estimados", "", f"- LLM: R$ {c['llm_brl_estimado']}", f"- Voz: US$ {c['tts_usd_estimado']}",
              f"- Chamadas remotas de imagem: {c['imagens_chamadas_remotas']}", f"- {c['nota']}",
              "", "## Desempenho", "", f"- Processamento: {d['segundos_de_processamento']} s para {d['duracao_video_s']} s de vídeo",
              f"- Execuções: {d['execucoes']}; aprovações: {d['aprovacoes']}; ajustes pedidos: {d['ajustes_pedidos']}",
              "", "| Etapa | Segundos | Falhas | Bloqueios |", "|---|---|---|---|"]
    lines += [f"| {n} | {s['segundos']} | {s['falhas']} | {s['bloqueios']} |" for n, s in d["etapas"].items()]
    p = r["procedencia"]
    lines += ["", "## Procedência", "", f"**Situação:** {p['status']}; sem licença ou origem: {p['sem_licenca_ou_origem']}", "",
              "| Arquivo | Origem | Modelo | Licença |", "|---|---|---|---|"]
    lines += [f"| {f['arquivo']} | {cell(f['origem'])} | {cell(f['modelo'] or '-')} | {cell(f['licenca'])} |" for f in p["arquivos"]]
    return "\n".join(lines) + "\n"


def write(ep_id: str, ep_dir: Path, cfg, state, current: dict | None = None) -> dict:
    report = build(ep_id, ep_dir, cfg, state, current)
    (ep_dir / "relatorio.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (ep_dir / "relatorio.md").write_text(to_markdown(report), encoding="utf-8")
    return report


def compare(workspace: Path, minimum: int = 3) -> dict:
    """Repeatability across independent episodes, from their stored reports."""
    rows, seen = [], set()
    for path in sorted((workspace / "episodios").glob("*/relatorio.json")):
        r = json.loads(path.read_text(encoding="utf-8"))
        if r.get("schema") != SCHEMA or r["conteudo_sha256"] in seen:
            continue
        seen.add(r["conteudo_sha256"])
        d = r["desempenho"]
        rows.append({"episodio": r["episodio"], "status": r["status"], "duracao_video_s": d["duracao_video_s"],
                     "processamento_por_segundo": d["processamento_por_segundo_de_video"],
                     "falhas": sum(s["falhas"] for s in d["etapas"].values()),
                     "ajustes_pedidos": d["ajustes_pedidos"],
                     "llm_brl_estimado": r["custos"]["llm_brl_estimado"]})
    ready = sum(row["status"] == "READY_FOR_HUMAN_REVIEW" for row in rows)
    status = "INSUFFICIENT_DATA" if len(rows) < minimum else "PASS" if ready == len(rows) else "FAIL"
    return {"status": status, "minimo_de_episodios": minimum, "episodios": rows, "sem_falha_critica": ready,
            "nota": "repetibilidade técnica; não mede audiência nem qualidade artística"}
