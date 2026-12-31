"""Ensaio de publicação: mostra o que iria para o YouTube, sem enviar. Escopo: docs/produto/MVP13-PUBLICACAO.md

    python scripts/publicar.py ensaio PASTA [--enviados workspace/enviados.json]

PASTA é a do motor (video.mp4, legendas.srt, dossie.json e ficha.json) mais pacote.json e a capa escolhida.
Grava ensaio.html e ensaio.json na PASTA. Sai com 0 se está pronto e com 1 se falta algo ou se é envio repetido.
Não existe comando de envio aqui: ele depende da tarefa 4 e de autorização do Founder.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vbp import publish  # noqa: E402

DIAS = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")
SITUACAO = {
    "PRONTO": ("ok", "Pronto para a sua autorização", "Nada impede o envio. Mesmo assim, nada foi enviado."),
    "FALTA": ("falta", "Ainda não dá para enviar", "Resolva a lista abaixo e rode o ensaio de novo."),
    "RECUSADO": ("recusa", "Recusado: este vídeo já foi enviado", "O mesmo vídeo não sai duas vezes."),
}
CSS = """
:root{color-scheme:light dark;--fundo:#f6f6f4;--papel:#fff;--tinta:#1c1c1a;--leve:#63635e;--linha:#dcdcd6;--ok:#17663a;--falta:#8a5200;--recusa:#a3231d}
@media(prefers-color-scheme:dark){:root{--fundo:#171716;--papel:#222220;--tinta:#efefea;--leve:#a9a9a2;--linha:#3b3b37;--ok:#7fd3a0;--falta:#f0b660;--recusa:#ff9c94}}
*{box-sizing:border-box}body{margin:0;background:var(--fundo);color:var(--tinta);font:16px/1.5 system-ui,sans-serif}
main{max-width:720px;margin:auto;padding:24px 16px 48px}h1{font-size:26px;line-height:1.2;margin:4px 0}h2{font-size:18px;margin:32px 0 8px}
.marca,.leve{color:var(--leve);font-size:14px;margin:0}.ok h1{color:var(--ok)}.falta h1{color:var(--falta)}.recusa h1{color:var(--recusa)}
.video{background:var(--papel);border:1px solid var(--linha);border-radius:12px;overflow:hidden;margin-top:20px}
.video img{display:block;width:100%;max-height:480px;object-fit:contain;background:#000}.vazia{padding:64px 16px;text-align:center;color:var(--leve);border-bottom:1px solid var(--linha)}
.video div.t{padding:12px 16px 16px}.video strong{font-size:18px;display:block;overflow-wrap:anywhere}
dl{display:grid;grid-template-columns:minmax(110px,170px) 1fr;margin:0;border-top:1px solid var(--linha)}dt,dd{margin:0;padding:10px 0;border-bottom:1px solid var(--linha);overflow-wrap:anywhere}dt{color:var(--leve);padding-right:12px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;background:var(--papel);border:1px solid var(--linha);border-radius:12px;padding:16px;margin:0}li{margin:6px 0;overflow-wrap:anywhere}
"""


def data_curta(value: str) -> str:
    when = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return f"{DIAS[when.weekday()]}, {when:%d/%m/%Y às %H:%M}"


def pagina(plan: dict, folder: Path) -> str:
    def e(value: object) -> str:
        return html.escape(str(value))

    kind, head, note = SITUACAO[plan["situacao"]]
    snippet, status = plan["metadata"]["snippet"], plan["metadata"]["status"]
    cover = '<div class="vazia">Sem capa escolhida</div>'
    if plan["capa"]:
        path = folder / plan["capa"]
        mime = "png" if path.suffix.lower() == ".png" else "jpeg"
        cover = f'<img alt="Capa escolhida" src="data:image/{mime};base64,{base64.b64encode(path.read_bytes()).decode()}">'
    when, said = plan["horario"], {True: "Sim", False: "Não", None: "Falta decidir"}
    offset = datetime.fromisoformat(when["sugerido"].replace("Z", "+00:00")).strftime("%z") if when else ""
    rows = [
        ("Canal", plan["canal"] or "Falta escolher"),
        ("Horário em Brasília", data_curta(when["brasilia"]) if when else "Falta definir"),
        ("Horário do público", f"{data_curta(when['sugerido'])} (fuso {offset[:3]}:{offset[3:]})" if when else "Falta definir"),
        ("Visibilidade", "Privado até o horário marcado; depois o YouTube torna público" if when else "Privado"),
        ("Feito para crianças", said[status["selfDeclaredMadeForKids"]]),
        ("Aviso de IA", said[status["containsSyntheticMedia"]] + (". O vídeo tem imagem gerada por IA" if plan["imagem_gerada"] else "")),
        ("Legenda", "Sim, em " + str(snippet["defaultLanguage"] or "idioma não informado") if plan["legendas"] else "Não"),
        ("Palavras-chave", ", ".join(snippet["tags"]) or "Nenhuma"),
        ("Código do arquivo", (plan["video_sha256"] or "sem vídeo")[:12]),
    ]
    issues = ([plan["recusa"]] if plan["recusa"] else []) + plan["faltas"]
    parts = [f'<header class="{kind}"><p class="marca">Ensaio de publicação. Nada foi enviado.</p><h1>{e(head)}</h1><p class="leve">{e(note)}</p></header>']
    if issues:
        parts.append(f"<h2>O que impede ({len(issues)})</h2><ul>" + "".join(f"<li>{e(i)}</li>" for i in issues) + "</ul>")
    if plan["avisos"]:
        parts.append("<h2>Avisos</h2><ul>" + "".join(f"<li>{e(i)}</li>" for i in plan["avisos"]) + "</ul>")
    parts.append(f'<section class="video">{cover}<div class="t"><strong>{e(snippet["title"] or "Sem título escolhido")}</strong>'
                 f'<p class="leve">{e(plan["canal"] or "canal a escolher")}</p></div></section>')
    parts.append("<h2>Como iria</h2><dl>" + "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in rows) + "</dl>")
    parts.append(f"<h2>Descrição, com os créditos</h2><pre>{e(snippet['description'] or 'Vazia')}</pre>")
    return ('<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Ensaio de publicação</title><style>{CSS}</style></head><body><main>{''.join(parts)}</main></body></html>\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("acao", choices=("ensaio",))
    parser.add_argument("pasta", type=Path)
    parser.add_argument("--enviados", type=Path, default=ROOT / "workspace" / "enviados.json", help="registro do que já foi enviado")
    args = parser.parse_args(argv)
    if not args.pasta.is_dir():
        parser.error(f"a pasta não existe: {args.pasta}")
    plan = publish.ensaiar(args.pasta, args.enviados)
    if not args.enviados.exists():
        plan["avisos"].append("ainda não existe registro de envios; a repetição só foi conferida pela ficha")
    (args.pasta / "ensaio.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (args.pasta / "ensaio.html").write_text(pagina(plan, args.pasta), encoding="utf-8")
    print("\n".join([f"ENSAIO: {plan['situacao']}. Nada foi enviado.", *filter(None, [plan["recusa"]]), *plan["faltas"], *plan["avisos"]]))
    return 0 if plan["situacao"] == "PRONTO" else 1


if __name__ == "__main__":
    raise SystemExit(main())
