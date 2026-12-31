"""Ensaio de publicação, leitura de resultados e diagnóstico, sem conta e sem envio. Escopo: docs/produto/MVP13-PUBLICACAO.md

    python scripts/publicar.py ensaio PASTA [--enviados workspace/enviados.json]
    python scripts/publicar.py resultados PASTA ARQUIVO --janela 7d --de 2027-01-05 --ate 2027-01-11
    python scripts/publicar.py diagnostico PASTA CANAL --janela 7d

ensaio: PASTA é a do motor mais pacote.json e a capa escolhida. Grava ensaio.html e ensaio.json.
resultados: ARQUIVO é o .csv ou .zip exportado do YouTube Studio. Preenche ficha.json e grava resultados.json e resultados.html.
diagnostico: CANAL é a pasta que guarda as pastas dos vídeos já lidos. Compara com a mediana e grava diagnostico.html em PASTA.
Sai com 0 se deu certo e com 1 se falta algo ou se foi recusado. Não existe comando de envio aqui.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vbp import publish, resultados  # noqa: E402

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


def _valor(key: str, value: object) -> str:
    if value is None:
        return "não informado"
    text = f"{value:,.2f}".rstrip("0").rstrip(".") if key.endswith("_pct") else f"{value:,.0f}"
    return text.translate(str.maketrans(",.", ".,")) + ("%" if key.endswith("_pct") else "")


PARCIAL = "podem cobrir só parte do público: o que passa no feed de Shorts pode ficar de fora"


def pagina_resultados(record: dict, data: dict, recusa: str | None, avisos: list[str]) -> str:
    e = html.escape
    kind, table = data["formato"], resultados.quadro(record, data)
    short = kind == "short"
    read = [w for w in resultados.JANELAS if any(table[w][k] is not None for k in resultados.NOMES)]
    main = "ficaram_pct" if short else "ctr_pct"
    order = ["ficaram_pct", "retencao_pct", "engajadas", "views"] if short else ["ctr_pct", "retencao_pct", "impressoes", "engajadas", "views"]
    order += [k for k in ("inscritos", "curtidas", "comentarios", "compartilhamentos") if k not in order]
    if kind is None:
        order.insert(2, "ficaram_pct")

    def rows(keys: list[str]) -> str:
        return "".join(f'<tr{" class=principal" if k == main and kind else ""}><th scope="row">{e(resultados.NOMES[k])}</th>'
                       + "".join(f'<td{" class=nulo" if table[w][k] is None else ""}>{_valor(k, table[w][k])}</td>' for w in read)
                       + "</tr>" for k in keys)

    def period(when: str) -> str:
        p = table[when]["periodo"]
        return "anotado à mão" if not p else " a ".join(f"{date.fromisoformat(p[k]):%d/%m/%Y}" for k in ("de", "ate"))

    head = "".join(f'<th scope="col">{int(w[:-1])} dias<br><span class="leve">{period(w)}</span></th>' for w in read)
    name = {"short": "Short", "longo": "Vídeo longo", None: "Formato não identificado"}[kind]
    parts = [f'<header class="{"recusa" if recusa else "ok"}"><p class="marca">Resultados do vídeo. Página privada, não publique.</p>'
             f'<h1>{"Leitura recusada" if recusa else "Resultados lidos"}</h1>'
             + (f"<p>{e(recusa[0].upper() + recusa[1:])}</p>" if recusa else "") + "</header>",
             f'<p><strong>{e(str(record.get("titulo") or "Sem título"))}</strong><br><span class="leve">{name}, canal {e(str(record.get("canal") or "não informado"))}</span></p>']
    if read:
        parts.append(f'<div class="rolar"><table><thead><tr><td></td>{head}</tr></thead><tbody>{rows(order)}</tbody></table></div>')
    waiting = [f"{int(w[:-1])} dias" for w in resultados.JANELAS if w not in read]
    if waiting:
        parts.append(f'<p class="leve">Ainda não lida: {" e ".join(waiting)}.</p>')
    if short and read:
        parts.append(f'<h2>Capa do Short</h2><p class="leve">Impressões e CTR {PARCIAL}. Aqui, a medida principal é quantos ficaram.</p>'
                     f'<div class="rolar"><table><tbody>{rows(["impressoes", "ctr_pct"])}</tbody></table></div>')
    if avisos:
        parts.append("<h2>Avisos</h2><ul>" + "".join(f"<li>{e(a)}</li>" for a in avisos) + "</ul>")
    notes = ["“Não informado” quer dizer que o arquivo não trouxe o número. Não é zero.",
             "A leitura de 24 horas é opcional e fica vazia por enquanto.",
             "Os dias são os do Studio, contados desde o dia da publicação.",
             "Views contam desde o primeiro quadro; por isso as engajadas aparecem ao lado."]
    if "retencao_pct" in order and any((table[w]["retencao_pct"] or 0) > 100 for w in read):
        notes.append("Retenção acima de 100% costuma indicar que o vídeo foi revisto.")
    parts.append("<h2>Como ler</h2><ul>" + "".join(f"<li>{n}</li>" for n in notes) + "</ul>")
    extra = (".rolar{overflow-x:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{padding:10px 8px;border-bottom:1px solid var(--linha);"
             "text-align:right;vertical-align:top;width:32%}th[scope=row]{text-align:left;font-weight:400;width:36%}.principal>*{font-weight:700;font-size:18px}.nulo{color:var(--leve);font-weight:400!important;font-size:14px!important}")
    return ('<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Resultados do vídeo</title><style>{CSS}{extra}</style></head><body><main>{''.join(parts)}</main></body></html>\n")


CAUSA = {"tema": "Tema ou alcance", "capa": "Capa ou título", "abertura": "Abertura", "ritmo": "Ritmo", "abertura ou ritmo": "Abertura ou ritmo"}
COMPARADO = {"ABAIXO": "abaixo", "NORMAL": "normal", "ACIMA": "acima", "SEM_DADO": "sem comparação", "POUCO_PUBLICO": "pouca gente para concluir"}


def pagina_diagnostico(record: dict, diag: dict) -> str:
    e, state = html.escape, diag["situacao"]
    days, short = int(diag["janela"][:-1]), diag["formato"] == "short"
    kind, head, note = {
        "CEDO": ("falta", "Ainda é cedo para concluir", f"Temos {diag['videos']} de {resultados.MINIMO} vídeos deste formato lidos em {days} dias."),
        "SEM_DADO": ("falta", "Faltam números para comparar", "O arquivo não trouxe as medidas, ou pouca gente viu o vídeo."),
        "PROBLEMA": ("recusa", f"Provável problema: {CAUSA.get(diag['problema'], '').lower()}", "É uma pista, não uma prova: um vídeo sozinho pode variar."),
        "NORMAL": ("ok", "Dentro do normal do canal", "Nenhuma medida ficou bem abaixo da mediana."),
        "ACIMA": ("ok", "Acima do normal do canal", "Todas as medidas ficaram bem acima da mediana."),
    }[state]
    parts = [f'<header class="{kind}"><p class="marca">Diagnóstico do vídeo. Página privada, não publique.</p><h1>{e(head)}</h1><p>{e(note)}</p></header>',
             f'<p><strong>{e(str(record.get("titulo") or "Sem título"))}</strong><br><span class="leve">{"Short" if short else "Vídeo longo"}, '
             f'canal {e(str(record.get("canal")))}, {days} dias</span></p>',
             f'<h2>Próximo passo</h2><p>{e(diag["proximo"])}</p>']
    if diag["medidas"]:
        body = "".join(f'<tr><th scope="row">{e(resultados.NOMES[m["medida"]])}</th><td>{_valor(m["medida"], m["valor"])}</td>'
                       f'<td>{_valor(m["medida"], m["mediana"]) if m["mediana"] is not None else "sem base"}</td>'
                       f'<td class="{m["situacao"].lower()}">{COMPARADO[m["situacao"]]}</td></tr>' for m in diag["medidas"])
        parts.append('<h2>Comparação</h2><div class="rolar"><table><thead><tr><td></td><th scope="col">Este vídeo</th><th scope="col">Mediana</th>'
                     f'<th scope="col">Situação</th></tr></thead><tbody>{body}</tbody></table></div>')
    if diag["avisos"]:
        parts.append("<h2>Avisos</h2><ul>" + "".join(f"<li>{e(a[0].upper() + a[1:])}.</li>" for a in diag["avisos"]) + "</ul>")
    if diag["medidas"]:
        notes = [f"Mediana dos outros {diag['videos'] - 1} vídeos do canal, no mesmo formato e na mesma janela.",
                 f"Diferença menor que {resultados.MARGEM:.0%} conta como normal. Esse limite é escolha nossa e ainda não foi provado."]
        if short:
            notes.append("Em Shorts, impressões e CTR ficam fora da conta, porque podem cobrir só parte do público.")
        parts.append("<h2>Como ler</h2><ul>" + "".join(f"<li>{n}</li>" for n in notes) + "</ul>")
    extra = (".rolar{overflow-x:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{padding:10px 6px;border-bottom:1px solid var(--linha);"
             "text-align:right;vertical-align:top}thead th{font-size:14px}th[scope=row]{text-align:left;font-weight:400}.abaixo{color:var(--recusa);font-weight:700}.acima{color:var(--ok);font-weight:700}")
    return ('<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>Diagnóstico do vídeo</title><style>{CSS}{extra}</style></head><body><main>{''.join(parts)}</main></body></html>\n")


def diagnostico(args: argparse.Namespace) -> int:
    """Na tela só sai a situação: a causa provável e os números ficam na página, que é privada."""
    try:
        resultados.fora_do_git(args.pasta)
        diag = resultados.diagnosticar(args.pasta, args.canal, args.janela)
    except resultados.Recusa as error:
        print(f"DIAGNOSTICO: RECUSADO\n{error}")
        return 1
    record, _ = resultados.carregar(args.pasta)
    (args.pasta / resultados.DIAGNOSTICO).write_text(pagina_diagnostico(record, diag), encoding="utf-8")
    print(f"DIAGNOSTICO: {'CEDO, ' + str(diag['videos']) + ' de ' + str(resultados.MINIMO) + ' vídeos' if diag['situacao'] == 'CEDO' else 'PRONTO'}. "
          f"Abra {resultados.DIAGNOSTICO}.")
    return 0


def ensaio(args: argparse.Namespace) -> int:
    plan = publish.ensaiar(args.pasta, args.enviados)
    if not args.enviados.exists():
        plan["avisos"].append("ainda não existe registro de envios; a repetição só foi conferida pela ficha")
    (args.pasta / "ensaio.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (args.pasta / "ensaio.html").write_text(pagina(plan, args.pasta), encoding="utf-8")
    print("\n".join([f"ENSAIO: {plan['situacao']}. Nada foi enviado.", *filter(None, [plan["recusa"]]), *plan["faltas"], *plan["avisos"]]))
    return 0 if plan["situacao"] == "PRONTO" else 1


def leitura(args: argparse.Namespace) -> int:
    """Na tela só saem situação e avisos: registro de execução pode ser público, e os números são privados."""
    refused, done = None, {"situacao": "RECUSADA", "avisos": []}
    try:
        done = resultados.ler(args.pasta, args.arquivo, args.janela, args.de, args.ate, args.exportado_em, args.publicado_em,
                              dict(args.coluna), args.corrigir)
    except resultados.Recusa as error:
        refused = str(error)
    print("\n".join([f"RESULTADOS: {done['situacao']}", *filter(None, [refused]), *done["avisos"]]))
    try:
        resultados.fora_do_git(args.pasta)
        record, data = resultados.carregar(args.pasta)
        (args.pasta / resultados.PAGINA).write_text(pagina_resultados(record, data, refused, done["avisos"]), encoding="utf-8")
    except resultados.Recusa:
        pass   # sem ficha válida ou em pasta pública não há página; o motivo já saiu acima
    return 1 if refused else 0


def _coluna(text: str) -> tuple[str, str]:
    key, sep, name = text.partition("=")
    if not sep or not key.strip() or not name.strip():
        raise argparse.ArgumentTypeError('escreva MEDIDA="nome da coluna"')
    return key.strip(), name.strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    actions = parser.add_subparsers(dest="acao", required=True)
    one = actions.add_parser("ensaio", help="mostra o que iria para o YouTube, sem enviar")
    one.add_argument("pasta", type=Path)
    one.add_argument("--enviados", type=Path, default=ROOT / "workspace" / "enviados.json", help="registro do que já foi enviado")
    two = actions.add_parser("resultados", help="lê o arquivo exportado do YouTube Studio")
    two.add_argument("pasta", type=Path)
    two.add_argument("arquivo", type=Path)
    two.add_argument("--janela", required=True, choices=tuple(resultados.JANELAS))
    two.add_argument("--de", required=True, type=date.fromisoformat, help="primeiro dia do período escolhido no Studio")
    two.add_argument("--ate", required=True, type=date.fromisoformat, help="último dia do período escolhido no Studio")
    two.add_argument("--exportado-em", type=date.fromisoformat, help="dia da exportação; sem isso, hoje")
    two.add_argument("--publicado-em", type=date.fromisoformat, help="só se o arquivo não disser")
    two.add_argument("--coluna", action="append", default=[], type=_coluna, metavar='MEDIDA="NOME"', help="explica uma coluna desconhecida")
    two.add_argument("--corrigir", action="store_true", help="troca uma leitura diferente e guarda a anterior")
    three = actions.add_parser("diagnostico", help="compara o vídeo com a mediana do canal")
    three.add_argument("pasta", type=Path)
    three.add_argument("canal", type=Path, help="pasta que guarda as pastas dos vídeos do canal")
    three.add_argument("--janela", required=True, choices=tuple(resultados.JANELAS))
    args = parser.parse_args(argv)
    if not args.pasta.is_dir():
        parser.error(f"a pasta não existe: {args.pasta}")
    if args.acao == "diagnostico" and not args.canal.is_dir():
        parser.error(f"a pasta não existe: {args.canal}")
    return {"ensaio": ensaio, "resultados": leitura, "diagnostico": diagnostico}[args.acao](args)


if __name__ == "__main__":
    raise SystemExit(main())
