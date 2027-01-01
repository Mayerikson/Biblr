"""Da pasta do vídeo pronto à pasta POSTAR (MVP12, tarefa 5). Não usa IA nem internet, não publica e não aprova sozinho.

python scripts/postar.py                          pergunta a pasta do vídeo; é o que o ABRIR.bat do Windows usa
python scripts/postar.py PASTA                    monta, abre a página, faz as perguntas e, com o seu APROVO, cria a pasta POSTAR
python scripts/postar.py PASTA --checar           só confere o video.json e os arquivos
python scripts/postar.py PASTA --previa LUGAR     monta sem perguntar e guarda em LUGAR uma pasta AINDA-NAO-POSTAR
python scripts/postar.py --destino LUGAR          troca o lugar das pastas POSTAR, escolhido uma vez

A pasta do vídeo só é lida. Nenhuma pasta que já existe é apagada ou alterada: se o nome já existe, sai com -2, -3...
"""
from __future__ import annotations

import argparse
import contextlib
import html
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import webbrowser
from datetime import date
from pathlib import Path
from types import SimpleNamespace

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
ROOT = Path(__file__).resolve().parents[1]
AJUSTES = Path.home() / ".biblr-postar.json"
HISTORICO = Path.home() / ".biblr-postados.json"      # os vídeos que já tiveram pacote aprovado neste computador
INICIO = ROOT / "inicio.json"                          # vem no zip particular: pasta dos vídeos e o que já foi postado antes. Nunca no repositório
DE_NOVO = "PREPARAR DE NOVO"


def faltando() -> list[str]:
    out = [] if shutil.which("ffmpeg") and shutil.which("ffprobe") else ["Falta o FFmpeg neste computador. Instale em https://ffmpeg.org/download.html"]
    try:
        import PIL  # noqa: F401
    except ImportError:
        out.append("Falta o Pillow, a parte do Python que desenha as capas. Instale com: python -m pip install Pillow")
    return out


def perguntas(out: Path, done: dict, again: list[str] = ()) -> str:
    """A página que o Founder olha enquanto responde. As imagens ficam ao lado dela."""
    import publicar
    from vbp import pacote, postagem

    e, data, shots = html.escape, done["dados"], done["imagens"]
    rows = json.loads((out / "capas.json").read_text(encoding="utf-8"))["capas"]

    def grid(items: list[dict]) -> str:
        return '<div class="grade">' + "".join(f'<figure><a href="imagens/{i["arquivo"]}" target="_blank"><img src="imagens/{i["arquivo"]}" alt="{e(i["legenda"])}"></a>'
                                               f'<figcaption>{e(i["legenda"])}</figcaption></figure>' for i in items) + "</div>"

    def medidas(row: dict) -> str:
        said, points, room = row["horizontal"], row["pontos"]["criterios"], row["espaco_livre"]
        small = points["leitura"]["medido"]
        return (f'Medido: {str(row["medido_total"]).replace(".", ",")} de 60. Leitura no celular {small:g} de 20, espaço livre {room["medido"]:g} de {room["maximo"]}, '
                f'contraste {points["contraste_letra"]["medido"]:g} de 10, personagem ocupa {said["assunto_pct"]:g}% da capa').replace(".", ",").replace(" de 60,", " de 60.")

    check = "".join(f"<li>{e(c)}</li>" for c in postagem.CONFERIR)
    covers = "".join(f'<figure><img src="{r["horizontal"]["arquivo"]}" alt="Capa {r["capa"]}"><figcaption><strong>Capa {r["capa"]}'
                     f'{" (a escolhida)" if r["capa"] == 1 else ""}</strong><br>{medidas(r)}<br>O vídeo diz: “{e(r["prova"])}”<br>De quem fez: {e(r["motivo"])}'
                     + "".join(f"<br>Aviso: {e(a)}." for a in r["avisos"]) + "</figcaption></figure>" for r in rows)
    facts = "".join(f'<li>{e(f["afirmacao"])} (fala {", ".join(map(str, f["falas"]))})<br>'
                    + " · ".join(f'<a href="{e(s["endereco"])}" target="_blank" rel="noreferrer">{e(s["nome"])}</a>' for s in f["fontes"]) + "</li>" for f in data["fatos"])
    repeated = ('<div class="alerta"><strong>Atenção: este vídeo pode já estar no canal.</strong><ul>' + "".join(f"<li>{e(a)}</li>" for a in again) + "</ul></div>") if again else ""
    without = ", ".join(map(str, shots["sem_personagem"]))
    body = f"""<p class="marca">Nada foi aprovado nem publicado.</p>{repeated}<h1>{e(data['titulos'][0])}</h1>
<p>Responda na janela do programa, na mesma ordem. Clique em uma imagem para ver maior.</p>
<h2>1. Que nota você dá ao vídeo?</h2><p class="leve">Abaixo de {postagem.NOTA_MINIMA}, o pacote trava.</p><video controls src="video.mp4"></video>
<h2>2. Capa: aceita ou veta?</h2><p class="leve">A ordem vem do que o programa mede, sem IA. Diferença de poucos pontos não quer dizer que uma é melhor, e pontos não preveem clique. Se vetar, entra a próxima.</p><div class="grade">{covers}</div>
<p><strong>Conferir.</strong> O programa não julga isto. Se a resposta for não, vete:</p><ul>{check}</ul>
<h2>3. Os olhos estão certos?</h2><p class="leve">O branco do brilho fica dentro da parte preta; a parte preta fica dentro do olho. Veja também a capa escolhida, mais abaixo.</p>{grid(shots['olhos'])}
<p class="leve">O programa achou os olhos em {shots['com_olhos']} de {shots['quadros']} momentos do vídeo e escolheu estes. Ele só amplia, não julga.</p>
<h2>4. O {e(data['personagem']['nome'])} tem oito braços?</h2><p class="leve">Braço atrás do corpo pode não aparecer. Responda não se algum sobra, some ou está quebrado.</p>{grid(shots['bracos'])}
{f'<p><strong>Não achei o personagem na cena {e(without)}. Olhe no vídeo.</strong></p>' if without else ''}
<h2>Olhos e braços nas capas (perguntas 3 e 4)</h2>{grid(shots['capas'])}
<h2>5. As fontes dizem isto?</h2><ul>{facts}</ul><p class="leve">Lidas em {date.fromisoformat(data['fontes_lidas_em']):%d/%m/%Y}.</p>
<h2>6. Dia e hora: aceita?</h2><p>{e(publicar.data_curta(pacote._ler_pacote(out)['horario_sugerido']))}</p>
{'<h2>Avisos</h2><ul>' + ''.join(f'<li>{e(a)}</li>' for a in done['avisos']) + '</ul>' if done['avisos'] else ''}
<h2>Textos</h2><pre>{e(postagem.textos(out))}</pre>"""
    extra = ("main{max-width:1100px}.grade{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:14px}figure{margin:0}"
             "img,video{display:block;width:100%;border-radius:8px}figcaption{font-size:14px;color:var(--leve);margin-top:4px}a{color:inherit}.alerta{border:2px solid var(--recusa);border-radius:12px;padding:12px 16px}")
    return ('<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Perguntas sobre o vídeo</title><style>{publicar.CSS}{extra}</style></head><body><main>{body}</main></body></html>\n")


def gravar_paginas(out: Path) -> dict:
    """Ensaio do MVP13 e página de conferência, com o estado de agora."""
    import pacote as cli
    import publicar
    from vbp import pacote

    now = pacote.conferir(out, cli.ENVIADOS)
    with contextlib.redirect_stdout(io.StringIO()):
        publicar.ensaio(SimpleNamespace(pasta=out, enviados=cli.ENVIADOS))
        cli.mostrar_conferencia(now, out)
    return now


def escolher_pasta(title: str, start: Path | None = None) -> str | None:
    """Janela do Windows para escolher pasta. Sem janela, devolve nada, e o programa pede o caminho escrito."""
    if os.environ.get("BIBLR_SEM_JANELA") or sys.platform != "win32":
        return None
    try:
        import tkinter
        from tkinter import filedialog

        root = tkinter.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        chosen = filedialog.askdirectory(parent=root, title=title, mustexist=True, initialdir=str(start) if start and start.is_dir() else None)
        root.destroy()
        return chosen or ""
    except Exception:      # instalação do Python sem a parte das janelas
        return None


def ler_ajustes(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def destino(ask) -> Path:
    """O lugar escolhido uma vez. Se sumiu, como um Drive desligado, pergunta de novo sem apagar a escolha antiga antes da hora."""
    if saved := ler_ajustes(AJUSTES).get("destino"):
        if Path(saved).is_dir():
            return Path(saved)
        print(f"Não achei a pasta que você tinha escolhido: {saved}")
    return pedir_destino(ask)


def pedir_destino(ask) -> Path:
    print("Escolha onde guardar as pastas POSTAR. Pode ser uma pasta copiada pelo Google Drive.")
    while True:
        text = escolher_pasta("Onde guardar as pastas POSTAR?")
        if text == "":
            raise KeyboardInterrupt
        try:
            return guardar_destino(text or ask("Arraste a pasta para cá e aperte Enter: "))
        except ValueError as error:
            print(error)


def guardar_destino(text: str) -> Path:
    from vbp import resultados

    clean = text.strip().strip("\"'")
    path = Path(clean).expanduser()
    if not clean or not path.is_dir():
        raise ValueError("Essa pasta não existe. Crie a pasta e tente de novo.")
    path = path.resolve()
    try:
        resultados.fora_do_git(path)
    except resultados.Recusa as error:
        raise ValueError("Essa pasta faz parte de um repositório do GitHub. Escolha outra, para o vídeo não ir parar em lugar público.") from error
    AJUSTES.write_text(json.dumps(ler_ajustes(AJUSTES) | {"destino": str(path)}, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def sim_ou_nao(ask, text: str) -> bool:
    while (answer := ask(text + " Digite sim ou não: ").strip().casefold()) not in ("sim", "não", "nao"):
        print("Não entendi.")
    return answer == "sim"


def perguntar(out: Path, ask) -> str | None:
    """As seis perguntas. Devolve o motivo da parada ou nada, se o pacote ficou pronto para o APROVO."""
    from vbp import pacote, postagem

    while True:
        try:
            score = postagem.dar_nota(out, ask("1. Que nota você dá ao vídeo, de 0 a 5? "))
            break
        except ValueError as error:
            print(f"Não entendi: {error}.")
    if score < postagem.NOTA_MINIMA:
        return f"Nota abaixo de {postagem.NOTA_MINIMA}: o pacote foi travado. Conte à conversa do vídeo o que precisa melhorar."
    if bother := ask("   O que mais incomodou? Se nada, aperte Enter: ").strip():
        postagem.atualizar_ficha(out, o_que_incomodou=bother)
    while True:
        number = Path(pacote._ler_pacote(out)["capa_escolhida"]).stem.rpartition("-")[2]
        answer = ask(f"2. Capa {number}: digite aceito ou veto: ").strip().casefold()
        if answer == "aceito":
            break
        if answer != "veto":
            print("Não entendi.")
        elif postagem.vetar_capa(out) is None:
            return "Você vetou as três capas. Peça três artes ou frases novas à conversa do vídeo."
    for item, text, stop in (
            (postagem.OLHOS, f"3. Os olhos estão certos no vídeo e na capa {number}?", "Os olhos precisam de correção no vídeo ou na arte da capa."),
            (postagem.BRACOS, f"4. Ele tem oito braços no vídeo e na capa {number}?", "Os braços precisam de correção no vídeo ou na arte da capa."),
            (postagem.FATOS, "5. As fontes dizem o que o vídeo ensina?", "Algum fato não bate com a fonte. Corrija antes de postar.")):
        if not sim_ou_nao(ask, text):
            return stop
        postagem.confirmar(out, item)
    while True:
        answer = ask("6. Dia e hora: digite aceito, ou escreva outro, como 05/01/2027 10:00: ").strip()
        try:
            postagem.aceitar_horario(out, "aceito" if answer.casefold() == "aceito" else answer)
            return None
        except ValueError as error:
            print(f"Não deu: {error}.")


def trabalhar(folder: Path, place: Path | None, ask, show) -> int:
    from vbp import pacote, postagem
    from vbp.state import sha256_file

    base = place or destino(ask)
    if base.resolve().is_relative_to(folder.resolve()):
        raise postagem.Parou(["O lugar das pastas POSTAR está dentro da pasta do vídeo, que eu só posso ler. Escolha outro lugar."])
    data = postagem.ler(folder)
    found = postagem.conferir_dados(folder, data)
    again = postagem.repetidos(data, sha256_file(found["video"]), folder, base, [INICIO, HISTORICO])
    if again:
        print("\n*** ATENÇÃO: ESTE VÍDEO PODE JÁ ESTAR NO CANAL ***\n" + "\n".join("- " + a for a in again)
              + "\nPostar outra vez cria um vídeo repetido. Confira em Conteúdo, no YouTube Studio.")
        if not place and ask(f"Para preparar mesmo assim, digite {DE_NOVO}. Para parar, só aperte Enter: ").strip() != DE_NOVO:
            print("PAROU. Nenhuma pasta POSTAR foi criada.")
            return 1
    # Só esta pasta temporária, criada agora, é apagada no fim.
    with tempfile.TemporaryDirectory(prefix="biblr-postar-", ignore_cleanup_errors=True) as temp:
        out, work = Path(temp) / "pacote", Path(temp) / "trabalho"
        out.mkdir()
        work.mkdir()
        print("Montando o pacote. Leva cerca de um minuto.")
        done = postagem.montar(folder, out, work)
        (out / "perguntas.html").write_text(perguntas(out, done, again), encoding="utf-8")
        if place:
            gravar_paginas(out)
            target = postagem.entregar(out, base, done["dados"], previa=True, repeated=again)
            shutil.copytree(out / "imagens", target / "nao-mexer" / "imagens")
            page = (out / "perguntas.html").read_text(encoding="utf-8").replace('src="video.mp4"', 'src="../1-video.mp4"')
            (target / "nao-mexer" / "perguntas.html").write_text(page, encoding="utf-8")
            print(f"Prévia pronta, sem aprovação: {target}")
            return 0
        show((out / "perguntas.html").as_uri())
        if stop := perguntar(out, ask):
            print(f"PAROU. {stop}\nNenhuma pasta POSTAR foi criada.")
            return 1
        now = gravar_paginas(out)
        if now["impede"]:
            raise postagem.Parou(now["impede"])
        show((out / "conferencia.html").as_uri())
        if ask("Leia a página que abriu. Para aprovar, digite APROVO: ").strip() != "APROVO":
            print("PAROU. Sem o APROVO, nenhuma pasta POSTAR foi criada.")
            return 1
        pacote.aprovar(out, now["codigo"])
        gravar_paginas(out)
        target = postagem.entregar(out, base, done["dados"], repeated=again)
        postagem.anotar_preparado(HISTORICO, done["dados"], out, target)
        print(f"PRONTO. Nada foi publicado. Abra esta pasta e siga o COMO-POSTAR.txt:\n{target}")
        if sys.platform == "win32" and not os.environ.get("BIBLR_SEM_JANELA"):
            os.startfile(target)
        return 0


def pedir_video(ask) -> Path:
    """A pasta do vídeo, pela janela ou arrastada. Começa onde o último vídeo estava."""
    kept = ler_ajustes(AJUSTES)
    start = kept.get("videos") or ler_ajustes(INICIO).get("pasta_dos_videos")
    if kept.get("destino"):
        print(f"As pastas POSTAR saem em: {kept['destino']}")
        if ask("Aperte Enter para continuar, ou digite trocar para mudar esse lugar: ").strip().casefold() == "trocar":
            pedir_destino(ask)
    print("Escolha a pasta do vídeo: a que tem o arquivo video.json.")
    text = escolher_pasta("Escolha a pasta do vídeo", Path(start) if start else None)
    if text == "":
        raise KeyboardInterrupt
    folder = Path((text or ask("Arraste a pasta do vídeo para cá e aperte Enter: ")).strip().strip("\"'"))
    if folder.is_dir():
        AJUSTES.write_text(json.dumps(ler_ajustes(AJUSTES) | {"videos": str(folder.resolve().parent)}, ensure_ascii=False, indent=1), encoding="utf-8")
    return folder


def main(argv: list[str] | None = None, ask=input, show=webbrowser.open) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pasta", type=Path, nargs="?")
    parser.add_argument("--checar", action="store_true")
    parser.add_argument("--previa", type=Path, metavar="LUGAR")
    parser.add_argument("--destino", metavar="LUGAR")
    args = parser.parse_args(argv)
    if missing := faltando():
        print("\n".join(["PAROU.", *missing]))
        return 1
    from vbp import postagem
    try:
        if args.destino:
            print("As pastas POSTAR vão sair em:", guardar_destino(args.destino))
            if not args.pasta:
                return 0
        if not args.pasta and not args.checar and not args.previa:
            args.pasta = pedir_video(ask)
        if not args.pasta or not args.pasta.is_dir():
            raise postagem.Parou(["Não achei a pasta do vídeo."])
        if args.previa and not args.previa.is_dir():
            raise postagem.Parou(["Não achei o lugar escolhido para a prévia."])
        if args.checar:
            postagem.conferir_dados(args.pasta, postagem.ler(args.pasta))
            print("TUDO CERTO com o video.json e os arquivos da pasta.")
            return 0
        return trabalhar(args.pasta, args.previa, ask, show)
    except postagem.Parou as error:
        print("PAROU. Falta resolver:\n" + str(error))
    except (EOFError, KeyboardInterrupt):
        print("\nPAROU. Nenhuma pasta POSTAR foi criada.")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"PAROU. Algo deu errado:\n{error}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
