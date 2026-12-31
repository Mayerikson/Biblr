"""Confere o corpo de bicho e de gente nas imagens desenhadas pela IA: cabeça, patas, rabo e partes grudadas.

Nasceu em 31/12/2026: um gato sem cabeça entrou no vídeo com nota 9 de encaixe e 9 de beleza. A ideia é a de `vbp/frame_inspector.py`, que só olha gente.
A IA nunca sabe o que se espera. Ela descreve as partes, e o código decide. Um defeito só vale quando dois olhares concordam: a imagem inteira e o corpo de perto.
"""
from __future__ import annotations

import base64
import io
from pathlib import Path

from . import revisor, texto

OK, DEFEITO, SEM_CORPO, NAO_CONFERIDO = "OK", "DEFEITO", "SEM CORPO", "NÃO CONFERIDO"
AVES = {"coruja", "aguia", "corvo", "pinguim", "flamingo", "pato", "galinha", "papagaio", "beija-flor"}
OUTROS = {"polvo": 8, "lula": 10, "aranha": 8, "caranguejo": 10, "camarao": 20, "abelha": 6, "formiga": 6, "borboleta": 6, "cobra": 0, "peixe": 0, "tubarao": 0, "raia": 0, "baleia": 0, "golfinho": 0, "agua-viva": 999}
SEM_CABECA_CLARA = {"polvo", "lula", "aranha", "caranguejo", "camarao", "abelha", "formiga", "borboleta", "agua-viva"}   # nestes, não ver a cabeça não é prova de defeito
BORDA = 30        # de 1000: corpo mais perto da borda que isto está cortado pelo enquadramento
ROSTO = {"head", "face", "eye", "ear", "nose", "mouth", "beak"}

PARTES = ("Report the anatomy visible in this picture, like someone tracing it with a pencil. Choose the largest animal or person. Report only what can be seen; never fill in a part because it usually exists. "
          "Boxes are [ymin, xmin, ymax, xmax] from 0 to 1000. Answer JSON only: {\"kind\": \"common English name, or none if there is no animal or person\", \"body\": [box around the whole body], "
          "\"end_a\": \"what is seen at one end of the body\", \"end_b\": \"what is seen at the opposite end\", \"eyes\": number visible, \"ears\": number visible, \"muzzle\": true if a nose, mouth or beak is visible, "
          "\"head\": [box around the head] or null, \"heads\": number of heads on this one body, \"legs\": number of legs or arms visible on this one body, \"tails\": number of tails on this one body, "
          "\"merged\": true if two parts or two bodies melt into each other}")
PERTO = "List the body parts visible in this picture. Answer JSON only: {\"parts\": [names chosen from: head, face, eye, ear, nose, mouth, beak, neck, leg, paw, foot, hand, back, belly, tail, fur, skin, none]}"


def imagem(path: Path, box: list[float] | None = None, margin: float = .12) -> str:
    """A imagem inteira ou um pedaço dela, ampliado."""
    from PIL import Image
    out = io.BytesIO()
    with Image.open(path) as picture:
        picture = picture.convert("RGB")
        if box:
            w, h = picture.size
            y0, x0, y1, x1 = (v / 1000 for v in box)
            dy, dx = (y1 - y0) * margin, (x1 - x0) * margin
            picture = picture.crop((round(max(0, x0 - dx) * w), round(max(0, y0 - dy) * h), round(min(1, x1 + dx) * w), round(min(1, y1 + dy) * h)))
            scale = 768 / max(picture.size)
            picture = picture.resize((max(1, round(picture.width * scale)), max(1, round(picture.height * scale))))
        picture.thumbnail((896, 896))
        picture.save(out, "JPEG", quality=92)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode("ascii")


def _caixa(value: object) -> list[float] | None:
    if not isinstance(value, list) or len(value) != 4 or not all(isinstance(v, (int, float)) and 0 <= v <= 1000 for v in value):
        return None
    return [float(v) for v in value] if value[2] - value[0] >= 15 and value[3] - value[1] >= 15 else None


def _conta(seen: dict, key: str) -> int:
    value = seen.get(key)
    return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else 0


def tipo(kind: object) -> tuple[int | None, bool]:
    """Máximo de patas e se a cabeça tem de aparecer. Bicho desconhecido só é conferido por cabeça a mais e corpo grudado."""
    found = revisor.bichos(kind)
    if {"person", "man", "woman", "boy", "girl", "child"} & set(str(kind).lower().split()):
        return 4, True   # dois braços e duas pernas
    if not found:
        return None, False
    name = sorted(found)[0]
    return 2 if name in AVES else OUTROS.get(name, 4), name not in SEM_CABECA_CLARA


def tem_rosto(seen: dict) -> bool:
    return _conta(seen, "eyes") > 0 or _conta(seen, "ears") > 0 or seen.get("muzzle") is True


def cortado(body: list[float]) -> bool:
    return min(body[:2]) <= BORDA or max(body[2:]) >= 1000 - BORDA


def perguntar(question: str, image: str) -> dict | None:
    try:
        seen = texto.ask(question, 0, [image], 700)
    except RuntimeError:
        return None
    return seen if isinstance(seen, dict) else None


def defeito(row: dict | None) -> str:
    """O que há de errado num desenho já conferido, em português, ou vazio."""
    seen = (row or {}).get("corpo") or {}
    return ", ".join(seen["motivos"]) if seen.get("situacao") == DEFEITO else ""


def conferir(path: Path, ask=perguntar) -> dict:
    """`ask(pergunta, imagem)` devolve o JSON da IA, ou None se ela não respondeu."""
    first = ask(PARTES, imagem(path))
    if not isinstance(first, dict) or not first.get("kind"):
        return {"situacao": NAO_CONFERIDO, "motivos": ["a IA não respondeu"], "olhares": []}
    if str(first["kind"]).strip().lower() == "none":
        return {"situacao": SEM_CORPO, "motivos": [], "olhares": [first]}
    body, limit, head = _caixa(first.get("body")), *tipo(first["kind"])
    looks = [first]
    lost = head and not tem_rosto(first)
    if head and not lost and (box := _caixa(first.get("head"))):   # ela disse que há cabeça: confere só aquele pedaço
        close = ask(PERTO, imagem(path, box, .25))
        looks.append({"perto_da_cabeca": close})
        parts = close.get("parts") if isinstance(close, dict) else None
        lost = isinstance(parts, list) and not {str(p).lower().rstrip("s") for p in parts} & ROSTO
    elif head and not lost:
        lost = True   # diz que há rosto, mas não sabe apontar onde
    odd = {"cabeca": lost, "cabecas": _conta(first, "heads") > 1, "patas": limit is not None and _conta(first, "legs") > limit, "rabos": _conta(first, "tails") > 1, "grudado": first.get("merged") is True}
    if not any(odd.values()):
        return {"situacao": OK, "motivos": [], "olhares": looks}
    second = ask(PARTES, imagem(path, body))
    looks.append(second)
    if not isinstance(second, dict):
        return {"situacao": NAO_CONFERIDO, "motivos": ["a IA não respondeu ao segundo olhar"], "olhares": looks}
    reasons = []
    if odd["cabeca"] and not (body and cortado(body)):
        again = tem_rosto(second)
        if again and (box := _caixa(second.get("head"))) and body:   # o segundo olhar também precisa mostrar onde
            close = ask(PERTO, imagem(path, _volta(box, body), .25))
            looks.append({"perto_da_cabeca": close})
            parts = close.get("parts") if isinstance(close, dict) else None
            again = isinstance(parts, list) and bool({str(p).lower().rstrip("s") for p in parts} & ROSTO)
        if not again:
            reasons.append("a cabeça não aparece")
    if odd["cabecas"] and _conta(second, "heads") > 1:
        reasons.append("mais de uma cabeça no mesmo corpo")
    if odd["patas"] and _conta(second, "legs") > limit:
        reasons.append(f"{_conta(second, 'legs')} patas; o possível é até {limit}")
    if odd["rabos"] and _conta(second, "tails") > 1:
        reasons.append("mais de um rabo")
    if odd["grudado"] and second.get("merged") is True:
        reasons.append("partes do corpo grudadas")
    return {"situacao": DEFEITO if reasons else OK, "motivos": reasons, "olhares": looks}


def _volta(box: list[float], body: list[float], margin: float = .12) -> list[float]:
    """Leva uma caixa medida no recorte do corpo de volta para a imagem inteira."""
    y0, x0, y1, x1 = body
    top, left = max(0, y0 - (y1 - y0) * margin), max(0, x0 - (x1 - x0) * margin)
    high, wide = min(1000, y1 + (y1 - y0) * margin) - top, min(1000, x1 + (x1 - x0) * margin) - left
    return [top + box[0] / 1000 * high, left + box[1] / 1000 * wide, top + box[2] / 1000 * high, left + box[3] / 1000 * wide]
