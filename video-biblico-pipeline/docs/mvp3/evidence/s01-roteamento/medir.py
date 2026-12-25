"""Sessão 01: mede o Atlas do G0, a legenda e o encaixe no render do motor. Evidência, não é código do motor.

    python medir.py legenda
    python medir.py atlas PASTA_G0      # pasta preparada como diz ../g0-atlas/README.md, até `python base.py`
    python medir.py montar PASTA_G0     # depois de `atlas`; usa vbp.renderers.ffmpeg e narração silenciosa
"""
import hashlib
import json
import os
import resource
import shutil
import statistics
import subprocess
import sys
import time
import wave
from pathlib import Path

CENAS = ((1, 3, "Um vento forte sopra a noite inteira.", 2.8), (2, 4, "As águas se abrem.", 1.6))
# Tempos marcados à mão no G0 (som.py). Cada lista é uma cena.
LEGENDA = [[("O mar,", .35, .95), ("na frente.", .95, 1.85)], [("O exército do faraó,", 2.4, 3.42), ("atrás.", 3.42, 4.2)],
           [("Moisés estende a mão,", 5.04, 6.42), ("e um vento forte", 6.62, 7.27), ("sopra a noite inteira.", 7.33, 9.2)],
           [("As águas se abrem.", 9.82, 11.05)], [("E o povo passa,", 11.28, 12.35), ("em terra seca.", 12.46, 13.6)]]


def legenda():
    def erro(grupos):
        achados = []
        for g in grupos:
            inicio, fim, pesos = g[0][1], g[-1][2], [len(c[0].split()) for c in g]
            achados += [abs(inicio + (fim - inicio) * sum(pesos[:i]) / sum(pesos) - g[i][1]) for i in range(1, len(g))]
        return {"trocas": len(achados), "erro_medio_s": round(statistics.mean(achados), 2), "erro_maximo_s": round(max(achados), 2)}
    return {"por_cena": erro(LEGENDA), "episodio_inteiro": erro([[c for g in LEGENDA for c in g]])}


def atlas(pasta):
    os.chdir(pasta)
    sys.path.insert(0, str(pasta))
    import atlas as motor
    from pint import CUT
    por_quadro = []
    for s in range(6):
        tempos = [CUT[s] + .05 + (CUT[s + 1] - CUT[s] - .1) * i / 4 for i in range(5)]
        motor.final(tempos[0])
        inicio = time.time()
        hashes = [hashlib.sha256(motor.final(t).tobytes()).hexdigest() for t in tempos]
        por_quadro.append(round((time.time() - inicio) / 5, 3))
    igual = hashes == [hashlib.sha256(motor.final(t).tobytes()).hexdigest() for t in tempos]
    medio = sum(p * (CUT[i + 1] - CUT[i]) for i, p in enumerate(por_quadro)) / 16
    for numero, s, _, _ in CENAS:
        quadros = round((CUT[s + 1] - CUT[s]) * 30)
        p = subprocess.Popen(f"ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -vf format=yuv420p "
                             f"-c:v libx264 -preset veryfast -crf 19 -an out/shot{numero}.mp4".split(), stdin=subprocess.PIPE)
        for i in range(quadros):
            p.stdin.write(motor.final(min(CUT[s] + i / 30 + 1e-4, CUT[s + 1] - 1e-3)).tobytes())
        p.stdin.close()
        assert p.wait() == 0
    return {"s_por_quadro_por_cena": por_quadro, "s_por_quadro": round(medio, 3), "mesmos_pixels_ao_repetir": igual,
            "pico_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, "estimativa_60s_min": round(medio * 1800 / 60, 1)}


def montar(pasta):
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
    from vbp import media
    from vbp.asset_registry import add_asset
    from vbp.config import load_config
    from vbp.renderers.base import RenderRequest
    from vbp.renderers.ffmpeg import FFmpegRenderer
    from vbp.state import sha256_file
    ep = pasta / "episodio"
    shutil.rmtree(ep, ignore_errors=True)
    for nome in ("videos", "audio"):
        (ep / nome).mkdir(parents=True)
    cfg = load_config(path=pasta / "sem-config.toml", overrides={
        "geral": {"workspace": str(pasta / "ws")}, "narracao": {"provedor": "silencio"}, "imagens": {"provedor": "externo"},
        "video": {"largura": 1920, "altura": 1080, "fps": 30, "continuous_shot_clock": True, "legenda_gravada": True}, "audio": {"ambiente": True}})
    cenas = []
    for numero, _, texto, duracao in CENAS:
        arquivo = f"videos/shot{numero}.mp4"
        shutil.copy(pasta / "out" / f"shot{numero}.mp4", ep / arquivo)
        add_asset(ep, file=arquivo, kind="video", license_name="código próprio; Natural Earth (domínio público); fontes OFL",
                  evidence="docs/mvp3/evidence/g0-atlas", rights_status="GENERATED", generated_by="biblr-atlas", model="g0-prototipo")
        with wave.open(str(ep / "audio" / f"cena_{numero:03d}.wav"), "wb") as w:
            w.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
            w.writeframes(bytes(int(48000 * duracao) * 2))
        cenas.append(dict(id=numero, texto=texto, plano="medio", movimento="static", native_clip=arquivo))
    quadro = {"cenas": cenas}
    media.make_images(quadro, ep, cfg)
    pedido, motor, inicio = RenderRequest(board=quadro, episode_dir=ep, config=cfg, run_id="s01"), FFmpegRenderer(), time.time()
    assert motor.validate(pedido) == []
    video = motor.render(pedido)["video"]
    segundos = round(time.time() - inicio, 1)
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", video, "-f", "null", "-"], check=True)
    fluxos = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", video]))["streams"]
    return {"montagem_s": segundos, "sha256": sha256_file(Path(video)),
            "fluxos": [{k: f.get(k) for k in ("codec_name", "width", "height", "nb_frames", "duration")} for f in fluxos]}


if __name__ == "__main__":
    acao = sys.argv[1]
    r = legenda() if acao == "legenda" else {"atlas": atlas, "montar": montar}[acao](Path(sys.argv[2]).resolve())
    print(json.dumps(r, ensure_ascii=False))
