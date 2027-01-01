"""Folha com filmagens escolhidas a olho: reabre cada página da lista do MVP11, confere a licença de novo e baixa o trecho marcado. Sem busca e sem IA.

O plano (docs/mvp7/provas/*.json) traz as falas, os fatos com a fonte e, em cada fala, a página da filmagem e o segundo em que ela começa.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import cenas, previa, provas, revisor, texto

ROOT = Path(__file__).resolve().parents[2]
PALAVRAS = (62, 150)   # texto escrito à mão chega a um minuto; o limite de 125 é para o modelo local
MINIMO = 9   # filmagens diferentes por vídeo, pedido do Founder


def conferir(plan: dict, known: dict[str, dict]) -> list[str]:
    """O que o código confere antes de abrir a rede."""
    parts, errors = plan["trechos"], texto.check_script(plan, plan["fatos"], PALAVRAS)
    pages = [p["filmagem"] for p in parts]
    errors += [f"fora da lista: {p}" for p in pages if p not in known]
    if len(set(pages)) != len(pages) or len(pages) < MINIMO:
        errors.append(f"são {len(set(pages))} filmagens em {len(pages)} cenas; precisam ser {MINIMO} ou mais, sem repetir")
    errors += [f"fato sem fonte lida: {f['fato']}" for f in plan["fatos"] if not all(str(f.get(k) or "").strip() for k in ("url", "trecho", "lido_em"))]
    ids = {f["id"] for f in plan["fatos"]}
    errors += [f"fala aponta para fato que não existe: {p['fala']}" for p in parts if not set(p.get("fatos", [])) <= ids]
    for n, (part, need) in enumerate(zip(parts, provas.reserva(plan)), 1):
        end = part["inicio"] + need
        if part["filmagem"] in known and end > part["ate"]:
            errors.append(f"cena {n}: precisa da filmagem até {end:.1f} s, e o trecho bom acaba em {part['ate']} s")
    return errors


def abrir(plan: dict, known: dict[str, dict], reopen) -> list[dict]:
    """Uma filmagem por fala, na ordem. Licença diferente da que está na lista, ou fonte fora do ar, para tudo e diz qual."""
    rows, sources = reopen([p["filmagem"] for p in plan["trechos"]])
    gaps = [f"{link}: {why}" for s in sources.values() for link, why in s["faltou"].items()] + [why for s in sources.values() for why in s["fora"]]
    if gaps:
        raise ValueError("filmagens que não abriram: " + "; ".join(gaps))
    found, out = {r["id"]: r for r in rows}, []
    if len(found) != len(plan["trechos"]) or len(rows) != len(found):
        raise ValueError(f"a lista pede {len(plan['trechos'])} filmagens e vieram {len(found)}")
    for part, row, need in zip(plan["trechos"], rows, provas.tempos(plan)):   # reabrir devolve na ordem pedida
        item = known[part["filmagem"]]
        rights = cenas.direitos(row["licenca"])
        if not rights or cenas.direitos(item["licenca"]) != rights:
            raise ValueError(f"licença mudou ou não serve: {part['filmagem']} ({row['licenca']})")
        if not row["autor"]:
            raise ValueError(f"sem autor para o crédito: {part['filmagem']}")
        out.append({"id": row["id"], "tipo": "video", "titulo": row["titulo"], "descricao": row["descricao"], "autor": row["autor"], "situacao": rights, "licenca": row["licenca"], "pagina": part["filmagem"],
                    "arquivo": row["arquivo"], "duracao": item["segundos"], "inicio": part["inicio"], "em": round(part["inicio"] + need / 2, 2), "olhada_por": plan["escolhida_por"]}
                   | ({"corte": part["corte"]} if part.get("corte") else {}))
    return out


def tira(clip: Path, seconds: float, target: Path) -> None:
    """Quatro momentos da cena numa imagem só, para o giro aparecer na folha."""
    from PIL import Image
    whole = Image.new("RGB", (896, 504))
    for k, at in enumerate((.05, .35, .65, .95)):
        shot = target.with_name(f"{target.stem}-{k}.jpg")
        if not cenas.frame(str(clip), seconds * at, shot, 448):
            raise ValueError(f"quadro não saiu: {clip.name}")
        with Image.open(shot) as image:
            whole.paste(image.resize((448, 252)), (k % 2 * 448, k // 2 * 252))
        shot.unlink()
    whole.save(target, "JPEG", quality=90)


def fazer(plan: dict, folder: Path, reopen) -> dict:
    known = {f["pagina"]: f for f in json.loads((ROOT / plan["lista"]).read_text(encoding="utf-8"))["filmagens"]}
    if errors := conferir(plan, known):
        raise ValueError("o plano não passou: " + "; ".join(errors))
    rows, thumbs, scenes = abrir(plan, known, reopen), folder / "miniaturas", []
    thumbs.mkdir(parents=True, exist_ok=True)
    for n, (part, row, seconds) in enumerate(zip(plan["trechos"], rows, provas.tempos(plan))):
        row["quadro"] = f"lista-{n:02d}.jpg"
        why = provas.testar(folder, plan, n, row)
        if not why:
            tira(folder / f"cenas/trecho-{n:02d}.mp4", seconds, thumbs / row["quadro"])
        print(f"cena {n + 1}:", why or "guardada", row["pagina"], flush=True)
        scenes.append(previa.cena(n, part, row, {}, plan["tema"], folder) | {"segundos": seconds, "olhada_por": row["olhada_por"], "movimento": "não medido"})
        if part.get("sem_barra"):   # fundo escuro conferido a olho, só nesta cena; nas outras o aviso continua
            scenes[-1]["avisos"] = [a for a in scenes[-1]["avisos"] if a != "Tem barra preta na borda."]
    options = [[r] for r in rows]
    board = {"titulo": plan["titulo"], "tema": plan["tema"], "duracao_estimada": round(sum(provas.tempos(plan)), 1), "avisos": previa.gerais(scenes), "cenas": scenes, "opcoes_sha256": previa.marca(options)}
    for name, data in (("roteiro.json", plan), ("candidatas.json", options), ("storyboard.json", board), ("lista.json", {"plano": plan["titulo"], "lista": plan["lista"]})):
        provas.gravar(folder / name, data)
    review = provas.provar(folder)
    board = provas.ler(folder / "storyboard.json")
    for scene, row in zip(board["cenas"], review["cenas"]):
        scene["movimento"] = f"{row['movimento']} (mínimo {revisor.MIN_MOVIMENTO}); tremido: {row['tremido']}"
    provas.gravar(folder / "storyboard.json", board)
    previa.folha_storyboard(board, folder)
    return review
