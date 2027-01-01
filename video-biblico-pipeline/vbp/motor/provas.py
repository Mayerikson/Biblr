"""Prova dos arquivos na folha: baixa, mede e guarda o que o vídeo vai usar, com as mesmas conferências da produção.

Antes, a folha mostrava uma miniatura e a produção baixava e escolhia de novo. Em 31/12/2026, três cenas aprovadas do céu vermelho
caíram por tremido depois da aprovação e viraram desenho parado (execução 53000383254). Agora o arquivo aprovado é o que vai para o vídeo.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import cenas, montagem, previa, revisor, voz

FOLGA, SOBRA = 1.2, .3      # o arquivo guardado é maior que a cena estimada: a voz só vem depois
MARGEM, ESTICA = .10, 1.35  # erro já visto entre a folha e a voz real: 40% virou 49%, e 5,4 s virou 7,3 s
MARCAS = ("REPROVADA:", "Quase parada:")


def ler(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def gravar(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def chave(row: dict | None) -> str:
    """Muda quando muda o arquivo, o segundo escolhido ou o corte da barra."""
    return hashlib.sha256(json.dumps([(row or {}).get(k) for k in ("id", "arquivo", "em", "corte")]).encode()).hexdigest()


def tempos(script: dict) -> list[float]:
    """Segundos estimados de cada cena, com a entrada e o respiro do fim, como na montagem."""
    out = [len(p["fala"]) / previa.LETRAS_POR_SEGUNDO for p in script["trechos"]]
    out = [s + sum(g or 0 for g in row) for s, row in zip(out, voz.alvos(script))]   # a pausa pedida também precisa de filmagem
    out[0] += montagem.LEAD
    out[-1] += montagem.END
    return [round(s, 2) for s in out]


def sem_defeito(view: dict) -> bool:
    """Texto, pessoa e assunto. Beleza e encaixe ficam com o olho do Founder, que vê a folha."""
    return bool(view) and not any(view.get(k) is True for k in ("text", "face", "wrong_subject"))


def testar(folder: Path, script: dict, n: int, row: dict, part: dict | None = None) -> str:
    """Baixa e confere o arquivo desta cena. Se passar, guarda em cenas/. Devolve o motivo da recusa, ou vazio."""
    home, row = folder / "cenas", {k: v for k, v in row.items() if k != "aprovada"} | ({"aprovada": True} if row.get("gerada") else {})
    parts = [part if part and k == n else p for k, p in enumerate(script["trechos"])]
    got = cenas.pick({**script, "trechos": parts}, [[row] if k == n else [] for k in range(len(parts))], n, home, guardar(script, n), sem_defeito)
    if got["origem"] == "gerar":
        last = got["olhadas"][-1]
        return last.get("recusa", "").removeprefix("ValueError: ") or previa.motivo(last["visto"])
    gravar(home / f"trecho-{n:02d}.json", got | {"chave": chave(row)})
    return ""


def reserva(script: dict) -> list[float]:
    """Quanto de filmagem guardar por cena. A folga é sobre a fala, que é estimada; a pausa pedida tem tamanho exato."""
    still = [sum(g or 0 for g in row) for row in voz.alvos(script)]
    return [(s - p) * FOLGA + p + SOBRA for s, p in zip(tempos(script), still)]


def guardar(script: dict, n: int) -> float:
    """Na lista pronta, guarda até metade a mais, sem passar do trecho bom: a voz real pode ser mais lenta que a estimada."""
    part, need = script["trechos"][n], reserva(script)[n]
    return max(need, min(need * 1.5, part["ate"] - part["inicio"])) if "ate" in part else need


def escolhida(board: dict, options: list, n: int) -> dict | None:
    return next((r for r in options[n] if r["id"] == board["cenas"][n]["escolhida"]), None)


def guardada(folder: Path, n: int, row: dict | None) -> dict | None:
    """A cena já conferida, se ainda for a mesma da folha e o arquivo estiver intacto."""
    path = folder / f"cenas/trecho-{n:02d}.json"
    scene = ler(path) if row and path.is_file() else {}
    if scene.get("chave") != chave(row) or scene.get("origem") == "gerar":
        return None
    file = folder / "cenas" / scene["arquivo"]
    return scene if file.is_file() and hashlib.sha256(file.read_bytes()).hexdigest() == scene["sha256"] else None


def revisar(folder: Path, script: dict, board: dict, options: list) -> dict:
    """O revisor da produção sobre os arquivos guardados. Cena sem arquivo conta como parada e impede o vídeo."""
    scenes = [guardada(folder, n, escolhida(board, options, n)) for n in range(len(board["cenas"]))]
    review = revisor.revisar(script, [s or {"origem": "gerar", "tipo": None} for s in scenes], tempos(script), folder / "cenas")
    review["faltam"] = [n + 1 for n, s in enumerate(scenes) if not s]
    review["aprovado"] = review["aprovado"] and not review["faltam"]
    review["perto_do_limite"] = review["aprovado"] and (review["parado"] + MARGEM > revisor.MAX_PARADO or review["maior_trecho_parado_s"] * ESTICA > revisor.MAX_PARADO_SEGUIDO)
    return review


def provar(folder: Path) -> dict:
    """Confere as cenas que ainda não têm arquivo guardado e escreve o resultado medido na folha."""
    from . import troca
    board, options, script = troca.ler(folder)
    refused = {}
    for n, scene in enumerate(board["cenas"]):
        row = escolhida(board, options, n)
        if row and not guardada(folder, n, row):
            wish = next((w for t in reversed(board.get("trocas", [])) if n + 1 in t["trocadas"] and (w := t.get("pedidos", {}).get(str(n + 1)))), None)
            if why := testar(folder, script, n, row, troca.desejada(script["trechos"][n], wish)):
                refused[n] = why
    review = revisar(folder, script, board, options)
    for n, (scene, row) in enumerate(zip(board["cenas"], review["cenas"])):
        scene["avisos"] = [a for a in scene["avisos"] if not a.startswith(MARCAS)]
        if n in refused:
            scene["avisos"].insert(0, f"REPROVADA: {refused[n]}. Troque esta cena.")
        elif scene["tipo"] == "video" and not row["filmagem"]:
            scene["avisos"].insert(0, "Quase parada: o revisor conta como foto.")
    board["avisos"] = [a for a in board["avisos"] if "é imagem parada" not in a]
    board["prova"] = review
    gravar(folder / "storyboard.json", board)
    return review


def frase(review: dict) -> list[str]:
    """O que a folha diz ao Founder: a decisão primeiro, depois a conta."""
    count = (f"Medido nos arquivos: {review['parado']:.0%} de imagem parada (limite {revisor.MAX_PARADO:.0%}) e {review['maior_trecho_parado_s']:.1f} s seguidos sem filmagem "
             f"(limite {revisor.MAX_PARADO_SEGUIDO:.0f} s). O tempo de cada cena é estimado até a voz existir.")
    if review["aprovado"]:
        near = " Está perto do limite: com as pausas da voz, o vídeo ainda pode ser barrado." if review["perto_do_limite"] else ""
        return ["PODE IR PARA O VÍDEO." + near, count]
    why = ([f"trocar as cenas {', '.join(map(str, review['faltam']))}, que não têm arquivo aprovado"] if review["faltam"] else []) + review["motivos"]
    return ["AINDA NÃO PODE IR PARA O VÍDEO: " + "; ".join(why) + ".", count]


def exigir(folder: Path) -> dict[str, str]:
    """Última porta antes da voz: todos os arquivos aprovados presentes, intactos e dentro dos limites. Devolve a marca de cada um."""
    from . import troca
    board, options, script = troca.ler(folder)
    if not board.get("prova"):
        raise ValueError("esta folha é antiga e não tem os arquivos conferidos; rode a etapa trocar para gerar uma folha nova")
    review = revisar(folder, script, board, options)
    if not review["aprovado"]:
        raise ValueError(" ".join(frase(review)))
    return {str(n): guardada(folder, n, escolhida(board, options, n))["sha256"] for n in range(len(board["cenas"]))}
