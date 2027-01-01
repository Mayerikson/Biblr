"""Pacote de postagem (MVP12): textos, capas, horário sugerido e as escolhas do Founder. A régua escolhe uma capa e um título; o Founder só veta. Não publica e não aprova.

python scripts/pacote.py recortar PASTA --saida X [--sem-cenas 6,8] recorta e mede as cenas que podem virar capa
python scripts/pacote.py textos PASTA --saida X                     títulos, descrição e ideias de capa, pelo modelo local
python scripts/pacote.py capas PASTA [IDEIAS.json] --saida X        faz as três capas, pontua e sugere uma
python scripts/pacote.py julgar PASTA --saida X                     o modelo local elimina corpo com defeito e dá os pontos
python scripts/pacote.py montar PASTA --saida X                     grava pacote.json e pagina.html para o Founder
python scripts/pacote.py quadros PASTA                              lista os instantes sem legenda gravada
python scripts/pacote.py vetar SAIDA 2                              veta a capa 2 e passa para a próxima
python scripts/pacote.py vetar PASTA titulo                         veta o título e passa para o próximo

Depois de montar na própria pasta do vídeo, só com o que o Founder responder:
python scripts/pacote.py escolher PASTA --titulo 1 --capa 1 --infantil sim --aviso-ia sim --horario aceito --capa-conferida
python scripts/pacote.py conferir PASTA                             grava conferencia.html, com o ensaio do MVP13 e um código
python scripts/pacote.py aprovar PASTA --codigo CODIGO              só depois que o Founder digitar APROVO

montar para se já houver escolhas; --refazer apaga as escolhas e a aprovação. Rode conferir de novo antes de postar.

recortar usa pip install "rembg[cpu]". textos e julgar usam o Ollama local (scripts/studio-setup.sh base llm).
Os dois não cabem juntos na memória da máquina do GitHub. Rode recortar antes: ele termina e libera a memória.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import publicar  # noqa: E402
from publicar import data_curta  # noqa: E402
from vbp import packaging, pacote  # noqa: E402
from vbp.publish import BRASILIA  # noqa: E402

CRITERIOS = {"leitura": "Leitura", "composicao": "Composição", "complementa_titulo": "Complementa o título", "curiosidade": "Curiosidade",
             "diferente": "Diferente", "contraste_letra": "Contraste e letra", "publico": "Público"}
CSS = """:root{color-scheme:light dark;--fundo:#f6f6f4;--papel:#fff;--tinta:#1c1c1a;--leve:#63635e;--linha:#dcdcd6;--marca:#17663a}
@media(prefers-color-scheme:dark){:root{--fundo:#171716;--papel:#222220;--tinta:#efefea;--leve:#a9a9a2;--linha:#3b3b37;--marca:#7fd3a0}}
*{box-sizing:border-box}body{margin:0;background:var(--fundo);color:var(--tinta);font:16px/1.5 system-ui,sans-serif}main{max-width:720px;margin:auto;padding:24px 16px 48px}
h1{font-size:24px;line-height:1.25;margin:4px 0}h2{font-size:19px;margin:36px 0 10px}.leve{color:var(--leve);font-size:14px;margin:4px 0}
.item{background:var(--papel);border:1px solid var(--linha);border-radius:12px;padding:14px 16px;margin:10px 0;overflow-wrap:anywhere}.item strong{font-size:18px}
.sugerido{border:2px solid var(--marca)}.selo{color:var(--marca);font-weight:700;font-size:14px;margin:0}img{display:block;width:100%;border-radius:8px;margin:6px 0}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;margin:0}ul{padding-left:20px;margin:6px 0}"""


SEM_AUDIO = "Voz e música: licença NÃO conferida por este ensaio"
VOZ_IA = "O aviso de IA está vazio. Voz gerada por IA também conta para a sua decisão."
ENVIADOS = publicar.ROOT / "workspace" / "enviados.json"      # o mesmo registro do ensaio


def e(value: object) -> str:
    return html.escape(str(value))


def imagem(path: Path, alt: str) -> str:
    return f'<img alt="{e(alt)}" src="data:image/jpeg;base64,{base64.b64encode(path.read_bytes()).decode()}">'


def quadro_de_horario(horarios: dict | None) -> str:
    """As duas opções da tabela, nos dois fusos. Sugere; quem decide é o Founder."""
    if not horarios:
        return '<h2>Dia e horário</h2><div class="item">Sem sugestão. O motivo está em “O que falta”.</div>'
    parts = ['<h2>Dia e horário</h2><p class="leve"><strong>Hipótese, não medida neste canal. Quem decide é você.</strong></p>',
             '<p class="leve">' + (f"Vem de quando os canais infantis parecidos publicam vídeos desta duração, leitura de {e(horarios['estudo_em'])}"
                                   if horarios.get("estudo_em") else "As duas fontes da tabela, Buffer e SocialPilot, discordam entre si"
                                   + ("; a linha de Shorts vem só do SocialPilot" if horarios["formato"] == "short" else ""))
             + ". Tema, capa e retenção pesam mais que o horário.</p>"]
    for n, value in enumerate(horarios["opcoes"]):
        when = datetime.fromisoformat(value)
        zone = f"{when:%z}"
        first = '<p class="selo">Sugerido: o primeiro da tabela com pelo menos 24 h para você revisar</p>' if n == 0 else '<p class="leve">Outra opção</p>'
        parts.append(f'<div class="item{" sugerido" if n == 0 else ""}">{first}<strong>{e(data_curta(value))}</strong> <span class="selo">Confira se é feriado</span>'
                     f'<p class="leve">No fuso do público: {e(horarios["publico"])} ({zone[:3]}:{zone[3:]})</p>'
                     f'<p>Em Brasília: {e(data_curta(when.astimezone(BRASILIA).isoformat()))}</p></div>')
    parts.append('<p class="leve">Se a data passar, monte o pacote de novo.</p>')
    return "".join(parts)


def pagina(out: Path, pack: dict, textos: dict, capas: dict | None, horarios: dict | None = None) -> str:
    """Em cima, uma capa e um título. O resto fica fechado, só para quando o Founder vetar."""
    rows = capas["capas"] if capas else []
    chosen = next((r for r in rows if r["horizontal"]["arquivo"] == pack["capa_escolhida"]), None)
    title = pack["titulo_escolhido"] or "Título não escolhido"
    parts = ['<p class="leve">Pacote de postagem. Nada foi publicado nem aprovado.</p>', f"<h1>{e(title)}</h1>"]
    if pack["titulo_escolhido"] == textos["titulos"][0]["titulo"]:
        parts.append(f'<p class="leve">Por que este título: {e(textos["motivo_do_primeiro"])}.</p>')
    if chosen:
        best = chosen["capa"] == capas["capa_recomendada"]
        parts.append(f'<div class="item sugerido"><p class="selo">Capa {chosen["capa"]}, escolhida {"pela régua" if best else "por você"}</p>{imagem(out / chosen["horizontal"]["arquivo"], "Capa escolhida")}'
                     + (f'<p class="leve">Por que esta capa: {e(pacote.motivo(chosen))}.</p>' if best else "")
                     + f'<p class="leve">Imagem original (cena {e(chosen["cena"])}):</p>{imagem(out / chosen["original"], "Imagem original")}</div>')
    elif capas:
        parts.append('<div class="item"><strong>Nenhuma capa escolhida.</strong> Faltam os pontos ou nenhuma passou na régua.</div>')
    else:
        parts.append(f'<div class="item">{e(next(p for p in pack["pendencias"] if p.startswith(pacote.SEM_CAPA)))}</div>')
    parts.append('<details><summary>Outros títulos e capas</summary><p class="leve">Só para o caso de veto. Os pontos são hipótese: quem prova é o CTR.</p>')
    for n, row in enumerate(textos["titulos"], 1):
        parts.append(f'<div class="item"><strong>{n}. {e(row["titulo"])}</strong><p class="leve">O vídeo diz: “{e(row["prova"])}”</p></div>')
    for row in rows:
        points = row["pontos"]
        total = "Eliminada ou vetada" if row["vetada"] else f'{points["total"]} de 100' if points["total"] is not None else "sem pontos completos"
        notes = "; ".join(f'{name} {round((points["criterios"][k]["medido"] or 0) + (points["criterios"][k]["julgado"] or 0), 1)}/{points["criterios"][k]["maximo"]}' for k, name in CRITERIOS.items())
        parts.append(f'<div class="item"><strong>Capa {row["capa"]}</strong>' + ("" if row is chosen else imagem(out / row["horizontal"]["arquivo"], "Capa " + str(row["capa"])))
                     + f'<p class="leve">O vídeo diz: “{e(row["prova"])}”</p><p class="leve">{e(total)}. {e(notes)}</p>'
                     + ("<ul>" + "".join(f"<li>{e(a)}</li>" for a in row["avisos"]) + "</ul>" if row["avisos"] else "") + "</div>")
    parts.append("</details>")
    full = pacote.montar_descricao(pack["descricao"], pack["hashtags"], pack["creditos"])
    parts.append(f'<h2>Descrição, com fontes, créditos e hashtags</h2><div class="item"><pre>{e(full)}</pre></div>')
    parts.append(f'<h2>Palavras-chave</h2><div class="item">{e(", ".join(pack["palavras_chave"]))}</div>')
    parts.append(quadro_de_horario(horarios))
    todo = [*pack["pendencias"], "título e capa: já escolhidos pela régua; você só veta, se quiser",
            "feito para crianças: sim ou não. O seu canal é para crianças (decisão de 31/12), mas o campo fica vazio até você responder"]
    if pack["aviso_ia"] is None:
        todo.append(VOZ_IA)
    parts.append("<h2>O que falta</h2><ul>" + "".join(f"<li>{e(i)}</li>" for i in todo) + "</ul>")
    parts.append(f'<h2>Como responder</h2><div class="item">Se não gostar, escreva <strong>veto a capa</strong> ou <strong>veto o título</strong>: entra o próximo. Se gostar, responda, por exemplo: <strong>infantil sim, aviso de IA sim, horário aceito</strong>'
                 f'<p class="leve">Depois da resposta, você vê o ensaio e só então digita APROVO.</p></div><p><strong>{SEM_AUDIO}</strong></p>')
    return ('<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Pacote de postagem</title><style>{CSS}</style></head><body><main>{''.join(parts)}</main></body></html>\n")


def conferencia(now: dict, folder: Path) -> str:
    """A página do ensaio do MVP13, com a situação da aprovação em cima."""
    head = ("Pacote aprovado por você" if now["aprovado"] else "Ainda não dá para aprovar" if now["impede"] else "Pacote pronto para o seu APROVO")
    parts = [f"<h1>{head}</h1>"]
    if now["caiu"]:
        parts.append(f"<p><strong>{e(now['caiu'])}</strong></p>")
    if now["impede"]:
        parts.append("<p>Resolva antes de aprovar:</p><ul>" + "".join(f"<li>{e(i)}</li>" for i in now["impede"]) + "</ul>")
    if now["plano"]["metadata"]["status"]["containsSyntheticMedia"] is None:
        parts.append(f"<p>{VOZ_IA}</p>")
    if now["da_ficha"]:
        parts.append("<p>Não impede aprovar o pacote, mas impede enviar: " + e("; ".join(now["da_ficha"])) + ".</p>")
    parts.append(f'<p><strong>{SEM_AUDIO}</strong></p><p class="leve">Código desta página: {e(now["codigo"])}. O APROVO vale só para o que está aqui.</p>')
    box = '<section style="border:2px solid var(--linha);border-radius:12px;padding:8px 16px;margin-bottom:28px">' + "".join(parts) + "</section>"
    return publicar.pagina(now["plano"], folder).replace("<main>", "<main>" + box, 1)


def mostrar_conferencia(now: dict, folder: Path) -> int:
    (folder / "conferencia.html").write_text(conferencia(now, folder), encoding="utf-8")
    print("APROVADO. Nada foi enviado." if now["aprovado"] else "FALTA" if now["impede"] else "PRONTO PARA O SEU APROVO")
    print("\n".join([*filter(None, [now["caiu"]]), *("- " + i for i in now["impede"]), *("- para enviar: " + i for i in now["da_ficha"]),
                     SEM_AUDIO, "código: " + now["codigo"]]))
    return 1 if now["impede"] else 0


def ler(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def gravar(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def textos(args, out: Path) -> None:
    folder = pacote.Pasta(args.pasta)
    if not folder.dossie:
        raise ValueError("os textos precisam do dossie.json do motor")
    data = packaging.escrever_textos(folder.dossie)
    data["titulos"] = pacote.ordenar_titulos(data["titulos"], f"{folder.dossie['roteiro'].get('tema') or folder.dossie.get('tema') or ''} {folder.titulo}")
    data["motivo_do_primeiro"] = "diz o bicho e a curiosidade do vídeo; no empate, é o mais curto"
    gravar(out / "textos.json", data)
    for n, row in enumerate(data["titulos"], 1):
        print(f"{n}. {row['titulo']}")
    print("descrição:", data["descricao"], "|", data["palavras_chave"], data["hashtags"])
    try:
        ideas = pacote.sugerir_capas(folder, data["titulos"][0]["titulo"], ler(out / "recortes.json"), pacote.recortes_prontos(out))
        gravar(out / "ideias.json", {"julgado_por": None, **ideas})
        for row in ideas["cenas_vistas"]:
            print("cena", row["cena"], row["recusada"] or "ok", "-", row.get("mostra"))
        for idea in ideas["capas"]:
            print("ideia", json.dumps(idea, ensure_ascii=False))
    except (OSError, ValueError, RuntimeError) as error:      # sem capa, os textos continuam valendo
        gravar(out / "capas-falha.json", {"motivo": str(error)})
        print("SEM CAPA:", error)


def mostrar(data: dict) -> None:
    for row in data["capas"]:
        points = row["pontos"]
        total = f"{points['total']} de 100" if points["total"] is not None else f"{points['medido']} de 50 medidos, falta julgar"
        print(f"capa {row['capa']} ({row['tipo']}): {total}; " + ("; ".join(row["avisos"]) or "ok") + ("; vetada" if row["vetada"] else ""))
    print(f"escolhida pela régua: {data['capa_recomendada'] or 'nenhuma'} (não aprova e não prevê clique; quem aprova é o Founder)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("acao", choices=("recortar", "textos", "capas", "julgar", "montar", "quadros", "vetar", "escolher", "conferir", "aprovar"))
    parser.add_argument("pasta", type=Path)
    parser.add_argument("ideias", nargs="?", help="arquivo de ideias ou, em vetar, o número da capa")
    parser.add_argument("--saida", type=Path)
    parser.add_argument("--sem-cenas", default="", help="cenas proibidas em capa, contadas a partir de 1. Exemplo: 6,8")
    parser.add_argument("--refazer", action="store_true", help="em montar: apaga as escolhas e a aprovação")
    parser.add_argument("--titulo", type=int, help="número do título na página")
    parser.add_argument("--capa", type=int, help="número da capa na página")
    parser.add_argument("--infantil", choices=("sim", "nao"))
    parser.add_argument("--aviso-ia", choices=("sim", "nao"))
    parser.add_argument("--horario", help='"aceito" ou data com fuso, como 2027-01-08T15:00:00-03:00')
    parser.add_argument("--capa-conferida", action="store_true", help="o Founder olhou a imagem original")
    parser.add_argument("--codigo", help="em aprovar: o código da página que o Founder viu")
    args = parser.parse_args()
    if args.acao in ("escolher", "conferir", "aprovar") and args.saida:
        parser.error("use a pasta do vídeo, com o pacote.json dentro, sem --saida")
    if args.acao == "aprovar" and not args.codigo:
        parser.error("informe o --codigo da página que o Founder viu")
    if args.acao == "vetar" and not str(args.ideias).isdigit() and args.ideias != "titulo":
        parser.error("informe o número da capa ou a palavra titulo")
    if not all(n.strip().isdigit() for n in args.sem_cenas.split(",") if n.strip()):
        parser.error("em --sem-cenas, use números separados por vírgula")
    out = args.saida or args.pasta
    try:
        out.mkdir(parents=True, exist_ok=True)
        if args.acao == "quadros":
            free = getattr(pacote.Pasta(args.pasta), "limpos", None)
            print(" ".join(map(str, free)) if free else "quadros.zip já vem sem legenda: use o número da cena")
        elif args.acao == "vetar" and args.ideias == "titulo":
            print("título agora:", pacote.vetar_titulo(args.pasta))
        elif args.acao == "vetar":
            mostrar(pacote.vetar(args.pasta, int(args.ideias)))
        elif args.acao == "escolher":
            said = {"sim": True, "nao": False, None: None}
            print(*pacote.escolher(args.pasta, args.titulo, args.capa, said[args.infantil], said[args.aviso_ia], args.horario, args.capa_conferida),
                  "escolhas registradas", sep="\n")
            return mostrar_conferencia(pacote.conferir(args.pasta, ENVIADOS), args.pasta)
        elif args.acao == "conferir":
            return mostrar_conferencia(pacote.conferir(args.pasta, ENVIADOS), args.pasta)
        elif args.acao == "aprovar":
            return mostrar_conferencia(pacote.aprovar(args.pasta, args.codigo, ENVIADOS), args.pasta)
        elif args.acao == "recortar":
            for row in pacote.recortar_cenas(pacote.Pasta(args.pasta), out, {int(n) for n in args.sem_cenas.split(",") if n.strip()}):
                print("cena", row["cena"], row["recusada"] or "serve para " + " e ".join(row["serve"]), row.get("assunto_pct"), row.get("borda"))
        elif args.acao == "textos":
            textos(args, out)
        elif args.acao == "capas":
            ideas = ler(Path(args.ideias) if args.ideias else out / "ideias.json")
            mostrar(pacote.capas(args.pasta, ideas["capas"], out, julgado_por=ideas.get("julgado_por"),
                                 prontos=pacote.recortes_prontos(out)))
        elif args.acao == "julgar":
            written = ler(out / "textos.json")
            data = pacote.julgar(out, written["titulos"][0]["titulo"], pacote.Pasta(args.pasta).fala, written["modelo"])
            mostrar(data)
            if data["nenhuma_passou"]:
                first = data["rodada"] == 1
                print("NENHUMA CAPA PASSOU. " + ("Faça mais uma rodada: textos, capas e julgar." if first else "Foi a segunda rodada: pare e avise o Founder."))
                return 2 if first else 1
        else:
            written = ler(out / "textos.json")
            covers = ler(out / "capas.json") if (out / "capas.json").is_file() else None
            failure = ler(out / "capas-falha.json")["motivo"] if (out / "capas-falha.json").is_file() else None
            times = pacote.horarios_da_pasta(args.pasta)
            pack = pacote.montar(args.pasta, out, written, covers, failure, times, args.refazer)
            (out / "pagina.html").write_text(pagina(out, pack, written, covers, times), encoding="utf-8")
            print("pendências:", *("- " + p for p in pack["pendencias"]), sep="\n")
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"BLOQUEADO\n{error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
