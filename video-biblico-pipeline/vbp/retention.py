"""Formato de retenção do roteiro: regras que o código consegue conferir sozinho.

Ligado por `roteiro.formato_retencao = true`. Reprova forma (abertura lenta, resposta entregue cedo, saudação,
pedido de curtida no meio). Não mede se a história é boa: isso continua sendo nota humana e retenção real.
"""
from __future__ import annotations

import re

from .story_facts import GLUE, _akin, fold, words

OPENING_SECONDS = 10
ANSWER_AFTER = 0.6  # a resposta só pode começar depois de 60% da narração
MIN_STEPS = 2

GREETING = re.compile(
    r"^\W*(?:ol[áa]|oi|e a[íi]|bom dia|boa (?:tarde|noite)|(?:sejam? )?bem[- ]vind\w+|fala,? (?:galera|pessoal)|"
    r"(?:o )?meu nome|eu sou|neste v[íi]deo|nesse v[íi]deo|no v[íi]deo de hoje|hoje (?:eu )?vou)(?!\w)", re.I)
CROWD = re.compile(r"\b(?:galera|pessoal|voc[êe]s|minha gente|meus amigos|queridos irmãos)\b", re.I)
INVITE = re.compile(
    r"\b(?:inscrev\w+[- ]se|se inscrev\w+|(?:deix\w+|d[êea]) (?:o |um |seu |o seu )?like|"
    r"curt[ae] (?:o|este|esse) v[íi]deo|ativ\w+ o sininho)\b", re.I)

PROMPT = """
=== FORMATO DE RETENÇÃO (OBRIGATÓRIO; O CÓDIGO CONFERE) ===
- As primeiras {ABERTURA} palavras do gancho retomam o assunto do título. A primeira frase cabe nesse limite.
- Comece pelo assunto: sem saudação, apresentação ou "neste vídeo".
- O gancho cria uma dúvida e não a responde. A resposta só aparece no último terço da narração.
- Use pelo menos {ETAPAS} seções. Cada uma avança a história; nenhuma frase se repete.
- Se falar com quem assiste, fale com uma pessoa só. Nada de "pessoal", "galera" ou "vocês".
- Pedido de curtida ou inscrição, se houver, só na conclusão.
- Acrescente ao JSON: "retencao": {"pergunta": "a dúvida que o gancho cria?", "resposta": "trecho literal da
  narração, no último terço, que responde à dúvida"}
"""


def enabled(cfg) -> bool:
    return cfg.get_path("roteiro.formato_retencao", False) is True


def opening_words(cfg) -> int:
    return int(cfg.get_path("video.palavras_por_minuto", 140) * OPENING_SECONDS / 60)


def prompt_block(cfg) -> str:
    if not enabled(cfg):
        return ""
    return PROMPT.replace("{ABERTURA}", str(opening_words(cfg))).replace("{ETAPAS}", str(MIN_STEPS))


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?…])\s+", text.strip()) if words(s)]


def _content(text: str) -> list[str]:
    return [fold(w) for w in words(text) if len(w) > 2 and w.lower() not in GLUE]


def check(script: object, cfg) -> list[dict]:
    """Mesmo formato de `validate_script`: lista de {check, status, detail}. Roteiro malformado reprova."""
    out: list[dict] = []

    def add(name: str, ok: bool, detail: str) -> None:
        out.append({"check": name, "status": "PASS" if ok else "FAIL", "detail": "" if ok else detail})

    sections = script.get("secoes") if isinstance(script, dict) else None
    texts = [s.get("texto") for s in sections if isinstance(s, dict)] if isinstance(sections, list) else []
    fields = [script.get(k) for k in ("titulo", "gancho", "conclusao")] if isinstance(script, dict) else [None]
    if not texts or len(texts) != len(sections) or not all(isinstance(t, str) and words(t) for t in [*fields, *texts]):
        add("retencao_formato", False, "titulo, gancho, conclusao e o texto de cada seção são obrigatórios")
        return out
    title, hook, ending = fields
    limit, first = opening_words(cfg), len(words(_sentences(hook)[0]))
    add("retencao_primeira_frase", first <= limit,
        f"primeira frase com {first} palavras; em {OPENING_SECONDS} s cabem {limit}")
    promised = _content(f"{title} {script.get('texto_thumbnail', '')}")
    opening = _content(" ".join(words(hook)[:limit]))
    add("retencao_motivo_do_clique", any(_akin(a, b) for a in opening for b in promised),
        f"as primeiras {limit} palavras não retomam o assunto do título nem da capa")
    add("retencao_sem_saudacao", not GREETING.search(hook), "comece pelo assunto, sem saudação nem apresentação")

    full = " ".join([hook, *texts, ending])
    crowd = CROWD.search(full)
    add("retencao_uma_pessoa", not crowd, f"fala com uma multidão: {crowd.group(0) if crowd else ''}")
    early = INVITE.search(" ".join([hook, *texts]))
    add("retencao_convite_so_no_fim", not early, f"convite antes da conclusão: {early.group(0) if early else ''}")

    add("retencao_etapas", len(texts) >= MIN_STEPS, f"{len(texts)} etapa(s); mínimo de {MIN_STEPS}")
    seen, repeated = set(), []
    for sentence in _sentences(full):
        key = " ".join(fold(w) for w in words(sentence))
        if key in seen:
            repeated.append(sentence)
        seen.add(key)
    add("retencao_sem_repeticao", not repeated, f"frase repetida: {' / '.join(repeated)}")

    plan = script.get("retencao")
    question = plan.get("pergunta") if isinstance(plan, dict) else None
    answer = plan.get("resposta") if isinstance(plan, dict) else None
    add("retencao_pergunta", isinstance(question, str) and len(words(question)) >= 3 and question.strip().endswith("?"),
        "declare em retencao.pergunta a dúvida que o gancho cria, terminada em '?'")
    told = [fold(w) for w in words(full)]
    said = [fold(w) for w in words(answer)] if isinstance(answer, str) else []
    place = next((i for i in range(len(told) - len(said) + 1) if told[i:i + len(said)] == said), None) \
        if len(said) >= 3 else None
    if place is None:
        add("retencao_resposta_no_fim", False,
            "retencao.resposta deve ser um trecho literal da narração, com três palavras ou mais")
    else:
        add("retencao_resposta_no_fim", place >= ANSWER_AFTER * len(told),
            f"a resposta aparece em {place * 100 // len(told)}% da narração; só depois de {ANSWER_AFTER:.0%}")
    return out
