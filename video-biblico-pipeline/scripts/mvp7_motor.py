"""Motor do MVP 7 em etapas: um tema entra, um vídeo sai. Roda no GitHub gratuito, sem chave e sem assistente.

    python scripts/mvp7_motor.py previa PASTA --tema "Por que o polvo tem três corações?"
    python scripts/mvp7_motor.py ilustrar PASTA               # três imagens da prévia. O Founder decide se segue
    python scripts/mvp7_motor.py roteiro PASTA                # usa a prévia que estiver na pasta; sem ela, pede --tema
    python scripts/mvp7_motor.py voz PASTA --zonos PASTA_DO_ZONOS3/servers/ggml
    python scripts/mvp7_motor.py buscar PASTA                 # com --um-so, o vídeo inteiro usa um animal só
    python scripts/mvp7_motor.py lista PASTA --plano docs/mvp7/provas/coruja.json   # folha com filmagens já escolhidas a olho, sem buscar e sem IA
    python scripts/mvp7_motor.py storyboard PASTA             # folha com todas as cenas. O Founder decide se segue
    python scripts/mvp7_motor.py trocar PASTA --cenas "3, 7"  # troca só essas cenas da folha e prova que o resto não mudou
    python scripts/mvp7_motor.py desenhar-troca PASTA         # desenha as que ficaram sem filmagem, se o pedido permitir
    python scripts/mvp7_motor.py provar PASTA                 # baixa e mede os arquivos da folha. São eles que vão para o vídeo
    python scripts/mvp7_motor.py aprovar PASTA --por NOME     # sem isto, voz e montagem não rodam. Para se um arquivo falhar
    python scripts/mvp7_motor.py montar PASTA             # o revisor reprova animal errado e excesso de imagem parada
    python scripts/mvp7_motor.py revisar PASTA_COM_DOSSIE # confere um vídeo que já existe
    python scripts/mvp7_motor.py criticar PASTA           # crítico: folha ou vídeo final. Com --lacrar, guarda o resultado até a nota

Nada é publicado. A nota do vídeo é do Founder.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def srt(rows: list) -> str:
    stamp = lambda s: f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d},{int(round(s % 1 * 1000)) % 1000:03d}"
    return "\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n" for i, (a, b, text) in enumerate(rows, 1))


def credits(scenes: list[dict]) -> list[str]:
    out = []
    for scene in scenes:
        if scene["origem"] == "acervo":
            by = re.fullmatch(r"CC BY ([\d.]+)", scene["licenca"])
            rights = scene["licenca"] + (f" (https://creativecommons.org/licenses/by/{by[1]}/)" if by else "")
            line = f"Vídeo de {scene['autor'] or 'autor não informado'}, via Pixabay — {scene['licenca']} — {scene['pagina']}" if str(scene.get("id")).startswith("pixabay:") else f"{scene['titulo'][:90]} — {scene['autor'] or 'autor não informado'} — {rights} — {scene['pagina']}"
            if line not in out:
                out.append(line)
    return out


def report(script: dict, voice: dict, scenes: list[dict], checks: dict) -> str:
    real = sum(s["origem"] == "acervo" for s in scenes)
    lines = [f"# {script['titulo']}", "", f"**Tema:** {script['tema']}", "",
             f"**Jeito de contar:** {script.get('jeito', 'misterio')}. **Ângulo do autor:** {script.get('angulo') or 'não informado; sem ele, o vídeo pode parecer genérico'}.", "", f"**Cenas:** {real} reais e {len(scenes) - real} geradas por IA local. **Voz:** {voice['nome']}. **Custo:** R$ 0. **Publicado:** não.", "",
             "**Conferências:** " + "; ".join(f"{k}: {v}" for k, v in checks.items()), "", "## Narração", ""]
    lines += [f"{i}. {p['fala']}  \n   {'cena real' if s['origem'] == 'acervo' else 'imagem gerada' + ('' if s.get('aprovada') else ' (o olho da IA não aprovou)')}: {p['mostrar']}"
              for i, (p, s) in enumerate(zip(script["trechos"], scenes), 1)]
    lines += ["", "## Fatos e provas", ""] + [f"- {f['fato']} — “{f['trecho'][:220]}” ([{f['fonte']}]({f['url']}))" for f in script["fatos"]]
    lines += ["", "## Créditos para a descrição", ""] + [f"- {c}" for c in credits(scenes)]
    if real < len(scenes):
        lines += ["", "Há imagem gerada por IA: marcar conteúdo sintético na hora de publicar, se a plataforma pedir."]
    return "\n".join(lines) + "\n"


def barrar_defeito(scenes: list[dict]) -> None:
    """Nem o redesenho nem o acervo resolveram: quem decide é o Founder, na folha. O desenho que ele já aprovou lá passa."""
    from vbp.motor import corpo
    broken = [f"cena {n}: {why}" for n, s in enumerate(scenes, 1) if (why := corpo.defeito(s)) and not s.get("aprovada")]
    if broken:
        raise ValueError("DESENHO COM DEFEITO: " + "; ".join(broken) + ". Rode a etapa trocar na folha com essas cenas e diga no pedido o que quer ver")


def assemble(folder: Path) -> dict:
    from vbp.asset_registry import add_asset, validate_registry
    from vbp.motor import cenas, montagem, revisor, voz
    script, voice = read(folder / "roteiro.json"), read(folder / "voz/voz.json")
    scenes = [read(folder / f"cenas/trecho-{n:02d}.json") for n in range(len(script["trechos"]))]
    files = [folder / "cenas" / s["arquivo"] for s in scenes]
    approved, seconds = read(folder / "aprovacao.json").get("arquivos_sha256", {}), montagem.needs(script, voice)
    barrar_defeito(scenes)
    registry = folder / "assets_registry.json"
    registry.unlink(missing_ok=True)
    for scene, file in zip(scenes, files):
        if hashlib.sha256(file.read_bytes()).hexdigest() != scene["sha256"]:
            raise ValueError(f"{file.name} mudou depois da conferência")
        if approved.get(str(scene["trecho"])) != scene["sha256"]:
            raise ValueError(f"cena {scene['trecho'] + 1}: o arquivo não é o que foi aprovado na folha")
        generated = scene["origem"] != "acervo"
        add_asset(folder, file=f"cenas/{file.name}", kind=scene["tipo"], license_name=scene["licenca"], evidence=scene.get("pagina") or "gerada nesta execução", rights_status=scene["situacao"],
                  source_url="" if generated else scene["pagina"], creator=scene.get("autor", ""), generated_by="Biblr, motor MVP7" if generated else "", model=scene.get("modelo", ""))
    good, problems = validate_registry(folder)
    if not good:
        raise ValueError("direitos: " + "; ".join(problems[:4]))
    out = folder / "final"
    out.mkdir(exist_ok=True)
    review = revisor.revisar(script, scenes, seconds, folder / "cenas")
    write(out / "revisao.json", review)
    print(*review["cenas"], sep="\n", flush=True)   # a medida de cada cena fica no registro, mesmo se o vídeo for barrado
    slack = .03 if "pausa_entre_frases" in script else .4   # com pausa pedida, a filmagem não pode congelar nem um instante
    if short := [n for n, (s, file, need) in enumerate(zip(scenes, files, seconds), 1) if s["tipo"] == "video" and cenas.duration(str(file)) < need - slack]:
        raise ValueError(f"a fala ficou maior que a filmagem aprovada nas cenas {', '.join(map(str, short))}")
    if not review["aprovado"]:   # não gasta montagem num vídeo reprovado
        raise ValueError("REPROVADO pelo revisor: " + "; ".join(review["motivos"]))
    import soundfile   # só depois das conferências: elas não dependem do som
    audio, _ = soundfile.read(folder / "voz" / voice["arquivo"])
    details = montagem.render(script, voice, files, out / "imagem.mp4")
    montagem.sound(script, voice, audio, out / "som.wav")
    montagem.close(out / "imagem.mp4", out / "som.wav", out / "video.mp4")
    heard = round(voz.match(script, voz.hear(out / "video.mp4")), 3)
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(out / "video.mp4"), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    loud = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])
    checks = {"direitos": "ok", "revisor": f"aprovado, {review['parado']:.0%} de imagem parada", "fala entendida no vídeo final": heard, "volume": f"{loud} LUFS", "duração": f"{details['quadros'] / montagem.FPS:.1f} s"}
    if heard < .8 or not -17 <= loud <= -13:
        raise ValueError(f"o vídeo não passou na conferência: {checks}")
    (out / "imagem.mp4").unlink()
    (out / "legendas.srt").write_text(srt(details["legendas"]), encoding="utf-8")
    (out / "creditos.txt").write_text("Filmagens, com trechos cortados e cor ajustada:\n" + "\n".join(credits(scenes)) + "\n", encoding="utf-8")
    (out / "relatorio.md").write_text(report(script, voice, scenes, checks), encoding="utf-8")
    write(out / "dossie.json", {"schema": "biblr.dossie.v2", "titulo": script["titulo"], "tema": script["tema"], "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                "video_sha256": hashlib.sha256((out / "video.mp4").read_bytes()).hexdigest(), "roteiro": script, "voz": {k: v for k, v in voice.items() if k != "palavras"},
                                "cenas": scenes, "trilha": "composta por vbp/motor/montagem.py", "fonte": "Montserrat, OFL", "conferencias": checks, "custo_brl": 0, "assistente": bool(script.get("assistente")),
                                "publicado": False, "nota_do_founder": None})
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("etapa", choices=("previa", "ilustrar", "roteiro", "lista", "storyboard", "trocar", "desenhar-troca", "provar", "aprovar", "resumo", "voz", "buscar", "montar", "revisar", "criticar"))
    parser.add_argument("pasta", type=Path)
    parser.add_argument("--tema", default="")
    parser.add_argument("--jeito", choices=("misterio", "mito", "analogia"), default="misterio", help="jeito de contar a história")
    parser.add_argument("--angulo", default="", help="o olhar do autor sobre o tema, em uma frase (opcional)")
    parser.add_argument("--por", default="", help="quem aprovou o storyboard")
    parser.add_argument("--cenas", default="", help="números das cenas a trocar, separados por vírgula")
    parser.add_argument("--pedido", default="", help='o que o Founder quer ver: "7: sunset over sea, senão desenhar; 13: cortar"')
    parser.add_argument("--origem", default="", help="execução que gerou a folha, para o registro da troca")
    parser.add_argument("--desde", type=int, default=0, help="hora de início da etapa, em segundos, para medir o tempo")
    parser.add_argument("--execucao", default="", help="número da execução, para as instruções do resumo")
    parser.add_argument("--lacrar", action="store_true", help="guarda o parecer do crítico sem mostrar, até o Founder dar a nota")
    parser.add_argument("--plano", type=Path, help="roteiro com a filmagem e o segundo de cada fala, só em lista")
    parser.add_argument("--zonos", type=Path)
    parser.add_argument("--um-so", action="store_true", help="um animal só do começo ao fim (por enquanto, gato)")
    args = parser.parse_args()
    folder = args.pasta
    folder.mkdir(parents=True, exist_ok=True)
    if args.etapa in ("previa", "roteiro"):
        from vbp.motor import previa, texto
        ready = read(folder / "previa.json") if args.etapa == "roteiro" and (folder / "previa.json").is_file() else None
        theme = re.sub(r"\s+", " ", ready["tema"] if ready else args.tema).strip()
        if not 5 <= len(theme) <= 200:
            parser.error("--tema precisa ter de 5 a 200 letras")
        angle = re.sub(r"\s+", " ", ready["angulo_do_autor"] if ready else args.angulo).strip()
        if len(angle) > 200:
            parser.error("--angulo pode ter até 200 letras")
        if args.etapa == "previa":
            write(folder / "previa.json", previa.fazer(theme, args.jeito, angle))
            return 0
        script = texto.make(theme, ready["jeito"] if ready else args.jeito, angle, ready)
        write(folder / "roteiro.json", script)
        print("\n".join(f"{i}. {p['fala']}  [{p['mostrar']}]" for i, p in enumerate(script["trechos"], 1)))
        return 0
    if args.etapa == "ilustrar":
        from vbp.motor import previa
        data = previa.ilustrar(read(folder / "previa.json"), folder)
        write(folder / "previa.json", data)
        previa.folha_previa(data, folder)
        return 0
    if args.etapa == "lista":
        from scripts.folha_filmagens import reabrir
        from vbp.motor import lista, provas
        if not args.plano:
            parser.error("--plano é obrigatório")
        review = lista.fazer(read(args.plano), folder, reabrir)
        print("\n".join(provas.frase(review)), *review["cenas"], sep="\n")
        return 0   # folha reprovada também é resposta
    if args.etapa in ("trocar", "desenhar-troca"):
        from vbp.motor import previa, provas, troca
        done = troca.trocar(folder, args.cenas, args.origem, args.pedido, prove=provas.testar) if args.etapa == "trocar" else troca.desenhar(folder)
        board = read(folder / "storyboard.json")
        previa.folha_storyboard(board, folder)
        troca.folha(board, folder)
        print(json.dumps({k: done[k] for k in ("pedidas", "trocadas", "das_baixadas", "desenhar", "desenhadas", "segundos")}, ensure_ascii=False))
        return 0
    if args.etapa == "provar":
        from vbp.motor import previa, provas, troca
        review = provas.provar(folder)
        board = read(folder / "storyboard.json")
        previa.folha_storyboard(board, folder)
        if board.get("trocas"):
            troca.folha(board, folder)
        print("\n".join(provas.frase(review)), *review["cenas"], sep="\n")
        return 0   # folha reprovada também é resposta: o Founder vê o que trocar
    if args.etapa == "aprovar":
        from vbp.motor import previa, provas
        print(json.dumps(previa.aprovar(folder, args.por, provas.exigir(folder)), ensure_ascii=False))
        return 0
    if args.etapa == "resumo":
        from vbp.motor import previa
        (folder / "resumo.md").write_text(previa.resumo(folder, (time.time() - args.desde) / 60 if args.desde else 0, args.execucao), encoding="utf-8")
        return 0
    if args.etapa == "criticar":
        from vbp.motor import critico
        review = critico.criticar(folder)
        if args.lacrar:
            words = critico.lacrar(review, folder, args.origem)
        else:
            write(folder / "critica.json", review)
            words = critico.relatorio(review, args.origem)
        (folder / "critica.md").write_text(words, encoding="utf-8")
        print(words)
        return 0   # "NÃO PASSOU" é resposta, não falha da máquina
    if args.etapa == "revisar":
        # Confere um vídeo já pronto pelo dossiê: PASTA precisa ter dossie.json. O tempo por cena sai do trecho usado ou da média.
        from vbp.motor import revisor
        old = read(folder / "dossie.json")
        total = float(re.findall(r"[\d.]+", old["conferencias"]["duração"])[0])
        words = [max(1, len(p["fala"].split())) for p in old["roteiro"]["trechos"]]
        review = revisor.revisar(old["roteiro"], old["cenas"], [total * w / sum(words) for w in words])
        print(json.dumps({k: v for k, v in review.items() if k != "cenas"}, ensure_ascii=False, indent=1))
        return 0 if review["aprovado"] else 1
    if args.etapa in ("voz", "montar"):
        from vbp.motor import previa
        previa.exigir(folder)
    if args.etapa == "montar":
        print(json.dumps(assemble(folder), ensure_ascii=False))
        return 0
    script = read(folder / "roteiro.json")
    if args.etapa == "voz":
        from vbp.motor import voz
        if not args.zonos:
            parser.error("--zonos é obrigatório")
        voz.choose(script, voz.speak(script, args.zonos.resolve(), folder / "voz"), folder / "voz")
    if args.etapa == "buscar":
        from vbp.motor import cenas
        eyes = cenas.Eyes()
        if args.um_so:
            from vbp.motor import elenco, revisor
            rows = elenco.reunir(next(iter(sorted(revisor.assunto(script))), "nenhum animal"), len(script["trechos"]), folder / "miniaturas", eyes)
        else:
            rows = cenas.gather(script, folder / "miniaturas")
        options = cenas.rank(script, rows, folder / "miniaturas", eyes)
        write(folder / "busca.json", {"falhas": cenas.falhas})
        write(folder / "candidatas.json", options)
        for n, items in enumerate(options, 1):
            print(n, [(o["titulo"][:40], o["tipo"], o["semelhanca"]) for o in items])
    if args.etapa == "storyboard":
        from vbp.motor import cenas, previa, provas
        hook = read(folder / "previa.json")["gancho"] if (folder / "previa.json").is_file() else ""
        board = previa.montar(script, read(folder / "candidatas.json"), folder, cenas.approve, hook, provas.testar)
        if missing := read(folder / "busca.json")["falhas"] if (folder / "busca.json").is_file() else []:
            board["avisos"].insert(0, f"BUSCA INCOMPLETA: {len(missing)} falhas. Faltar cena aqui não prova que falte filmagem. " + "; ".join(missing[:4]) + ("; e outras." if len(missing) > 4 else "."))
        write(folder / "storyboard.json", board)
        previa.folha_storyboard(board, folder)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
