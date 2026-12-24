"""A local vision model looks at every generated frame before it is accepted.

It counts people and spots collages and stray text. It does not judge beauty, and
the picture never leaves this machine.
"""
from __future__ import annotations

import base64
import io
import json
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

QUESTION = """Inspect this single film frame for generation errors. Look carefully at every head, arm, hand and leg.
Answer only JSON:
{"heads": number of human heads visible, "bodies": number of separate human bodies, "fused_or_extra_parts": true if any body is merged with another, or has an extra or missing head, arm or leg not explained by framing, "split_image": true if the picture is a collage or shows two different scenes side by side, "text_or_watermark": true or false, "description": "one short sentence"}"""


def judge(seen: object, people: object) -> tuple[str, list[str]]:
    """Compare what was seen with what the storyboard asked for."""
    if not isinstance(seen, dict) or type(seen.get("heads")) is not int:
        return "NOT_RUN", ["resposta inesperada do inspetor"]
    problems = []
    if type(people) is int and 0 <= people <= 4 and seen["heads"] > people:
        problems.append(f"{seen['heads']} cabeça(s) para {people} pessoa(s)")
    if type(people) is int and people == 0 and seen.get("bodies") not in (0, None) and not problems:
        problems.append("pessoa em quadro vazio")
    for key, label in (("fused_or_extra_parts", "corpo deformado"), ("split_image", "imagem dividida"),
                       ("text_or_watermark", "texto na imagem")):
        if seen.get(key) is True:
            problems.append(label)
    return ("FAIL" if problems else "PASS"), problems


def look(image: Path, cfg) -> object:
    from PIL import Image
    url = str(cfg.get_path("imagens.inspetor_url", "http://127.0.0.1:11434/v1")).rstrip("/")
    if urlsplit(url).hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("o inspetor só usa servidor local")
    small = io.BytesIO()
    with Image.open(image) as picture:
        picture = picture.convert("RGB")
        picture.thumbnail((896, 896))
        picture.save(small, "JPEG", quality=90)
    data = "data:image/jpeg;base64," + base64.b64encode(small.getvalue()).decode("ascii")
    body = {"model": str(cfg.get_path("imagens.inspetor_modelo", "gemma4:12b")), "temperature": 0,
            "reasoning_effort": "none", "response_format": {"type": "json_object"},
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": QUESTION}, {"type": "image_url", "image_url": {"url": data}}]}]}
    request = urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=int(cfg.get_path("imagens.inspetor_timeout_s", 900))) as reply:
        return json.loads(json.loads(reply.read())["choices"][0]["message"]["content"])


def inspect(image: Path, scene: dict, cfg) -> dict:
    if cfg.get_path("imagens.inspetor", False) is not True:
        return {"status": "NOT_RUN", "problemas": ["inspetor desligado"]}
    try:
        seen = look(image, cfg)
    except (OSError, ValueError, KeyError, IndexError, TypeError, ImportError) as exc:
        return {"status": "NOT_RUN", "problemas": [f"inspetor indisponível: {type(exc).__name__}"]}
    status, problems = judge(seen, (scene.get("quadro") or {}).get("pessoas"))
    return {"status": status, "problemas": problems, "visto": seen if isinstance(seen, dict) else None,
            "modelo": str(cfg.get_path("imagens.inspetor_modelo", "gemma4:12b"))}
