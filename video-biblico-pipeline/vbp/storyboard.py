"""Etapa STORYBOARD: o "diretor" automático.

1. Divide a narração em cenas de ~N palavras (cada cena = 1 imagem).
2. Escolhe o enquadramento por REGRAS explícitas (palavra-gatilho → plano), com restrição de variedade
   (no máximo 2 planos iguais seguidos). Regras antes de LLM: custo zero e decisão explicável.
3. Classifica a função visual de cada cena para orientar documentários híbridos sem tratar ilustração
   gerada por IA como registro histórico.
4. Aplica a ficha de personagens e o estilo fixo ao prompt de imagem.
5. Opcional: LLM propõe composição e categoria; o CVI resolve divergências sem alterar campos estruturais.
Cada decisão vai para storyboard.json.explain.json com a regra e a palavra que a dispararam.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from .obs import redact
from .script import SENSITIVE, full_text, spoken_text

# Ordem = prioridade. (plano, motivo, palavras-gatilho)
SHOT_RULES: list[tuple[str, str, tuple[str, ...]]] = [
    ("dutch_angle", "conflito interior/instabilidade",
     ("atormentado", "angústia", "angustiado", "confusão", "tentação", "culpa", "loucura", "perturbado", "desespero")),
    ("low_angle", "poder/ameaça/autoridade",
     ("gigante", "rei", "exército", "poder", "trono", "ameaça", "faraó", "golias", "império", "soberano", "imponente")),
    ("high_angle", "vulnerabilidade/humildade",
     ("menino", "pequeno", "medo", "sozinho", "fraco", "humilde", "chorou", "ajoelhou", "prostrou", "frágil")),
    ("close_up", "detalhe decisivo/emoção",
     ("mão", "mãos", "pedra", "pedras", "olhos", "lágrima", "lágrimas", "carta", "espada", "pão", "cálice", "funda", "rosto")),
    ("pov", "perspectiva do personagem",
     ("viu", "olhou", "enxergou", "diante dele", "diante de si", "avistou", "contemplou")),
    ("birds_eye", "escala/visão geral",
     ("multidão", "nações", "terra inteira", "acampamento", "cidade inteira", "povo inteiro", "mar vermelho")),
    ("wide", "situar lugar/ambiente",
     ("vale", "deserto", "cidade", "mar", "monte", "montanha", "templo", "palácio", "campo", "rio", "jerusalém")),
]

SHOT_PROMPT = {
    "wide": "plano aberto de ambientação, mostrando a geografia e os elementos relevantes sem exigir personagens",
    "medium": "plano médio com composição definida pelo sujeito principal da cena",
    "close_up": "close-up detalhado do objeto, gesto ou elemento narrativo central",
    "low_angle": "câmera baixa olhando para cima, sujeito dominante e imponente",
    "high_angle": "câmera alta olhando para baixo, sujeito pequeno e vulnerável",
    "birds_eye": "vista aérea de cima, como um pássaro",
    "dutch_angle": "câmera inclinada (dutch angle), sensação de instabilidade",
    "pov": "ponto de vista em primeira pessoa do personagem",
}

SHOT_MOTION = {
    "wide": "pan_right", "medium": "zoom_in_slow", "close_up": "zoom_in", "low_angle": "tilt_up",
    "high_angle": "zoom_out", "birds_eye": "zoom_out_slow", "dutch_angle": "zoom_in_slow", "pov": "zoom_in",
}

# All motions supported by the renderer. SHOT_MOTION contains defaults, not an allowlist.
SUPPORTED_MOTIONS = frozenset({
    "zoom_in", "zoom_in_slow", "zoom_out", "zoom_out_slow",
    "pan_right", "pan_left", "tilt_up", "static", "dutch", "fixo",  # legacy alias for static
})

def _normalize_visual_text(value: str) -> str:
    """Normalização estável para regras lexicais em português."""
    normalized = unicodedata.normalize("NFKD", str(value).casefold())
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def classify_visual_with_evidence(text: str, documentary: bool = False) -> dict:
    """Classifica a função visual com evidências contextuais, sem contar títulos como geografia."""
    if not documentary:
        return {
            "tipo_visual": "ilustracao_narrativa",
            "scores": {"ilustracao_narrativa": 1},
            "confidence": 1.0, "margin": 1, "evidence": [],
        }

    low = _normalize_visual_text(text)
    rules = {
        "visualizacao_geografica": [
            ("mapa", 10), ("mapas", 10), ("coordenadas", 10), ("vista cartografica", 10),
            ("relacao espacial", 9), ("distancia entre", 8), ("trajeto", 8),
            ("localizacao exata", 8), ("distribuicao geografica", 8),
        ],
        "representacao_de_conservacao": [
            ("laboratorio", 10), ("conservacao cientifica", 10),
            ("conservacao preventiva", 9), ("imagem multiespectral", 10),
            ("fluorescencia", 9), ("controle de umidade", 9),
            ("controle de temperatura", 9), ("tecnicas nao invasivas", 9),
            ("digitalizacao", 7), ("armazenamento controlado", 9),
            ("manipulacao dos materiais", 6), ("trabalho de conservacao", 8),
            ("conservacao e pesquisa", 7),
        ],
        "representacao_de_artefato": [
            ("manuscritos do mar morto", 9), ("grande rolo de isaias", 12),
            ("rolo de isaias", 11), ("manuscrito", 7), ("manuscritos", 12),
            ("pergaminho", 7), ("pergaminhos", 7), ("fragmento", 6),
            ("fragmentos", 6), ("jarro", 5), ("recipiente antigo", 5),
            ("ceramica", 4), ("papiro", 6), ("artefato", 6), ("rolo", 6),
            ("documentos antigos", 5), ("testemunho textual", 5),
            ("testemunha antiga", 5), ("texto foi copiado", 7),
            ("texto copiado", 6),
        ],
        "reconstrucao_artistica": [
            ("escriba", 12), ("escribas", 12), ("copiavam textos", 10),
            ("copiava textos", 10), ("copiando textos", 10),
            ("pastores beduinos", 10), ("pastores", 8),
            ("lancou uma pedra", 10), ("procuravam um animal", 9),
            ("vida comunitaria", 8), ("comunidade judaica", 7),
            ("comunidades judaicas", 7), ("comunidade", 6),
            ("grupo reunido", 7), ("reuniao comunitaria", 8),
            ("vida religiosa", 6), ("vida cotidiana", 6),
            ("vida coletiva", 8), ("organizavam suas comunidades", 8),
            ("interpretar tradicoes", 6), ("debate", 5), ("ritual", 5),
        ],
        "paisagem_historica": [
            ("deserto da judeia", 10), ("falesias", 9), ("falesia", 9),
            ("regiao arida", 8), ("paisagem arida", 9),
            ("margens do mar morto", 8), ("areas proximas ao mar morto", 8),
            ("condicoes naturais da regiao", 8), ("clima arido", 8),
            ("baixa umidade", 8), ("ambientes mais umidos", 6),
            ("planicie", 7), ("relevo rochoso", 7), ("vale", 5),
            ("cavernas da regiao", 6), ("sitio arqueologico", 5),
            ("ruinas", 5), ("vegetacao", 4), ("horizonte", 3),
        ],
    }

    scores = {kind: 0 for kind in rules}
    evidence = []
    for kind, terms in rules.items():
        for term, weight in terms:
            # Uma regra lexical é contabilizada uma vez por termo; não há bônus duplicado.
            if re.search(rf"(?<!\w){re.escape(term)}(?!\w)", low):
                scores[kind] += weight
                evidence.append({"tipo_visual": kind, "termo": term, "peso": weight})

    # "Mar Morto" isoladamente pode ser apenas parte do nome da coleção.
    # Só recebe evidência geográfica quando a frase descreve margem, relevo ou ambiente.
    geographic_context = any(term in low for term in (
        "margens do mar morto", "margem do mar morto", "proximo ao mar morto",
        "proxima ao mar morto", "regiao do mar morto", "falésias", "falesias",
        "deserto da judeia", "regiao arida", "paisagem arida",
    ))
    if "mar morto" in low and geographic_context and not any(
        e["tipo_visual"] == "paisagem_historica" and e["termo"] in low
        for e in evidence
    ):
        scores["paisagem_historica"] += 5
        evidence.append({"tipo_visual": "paisagem_historica",
                         "termo": "mar morto em contexto geográfico", "peso": 5})

    # Atividade humana explícita prevalece sobre a simples menção de artefatos usados na ação.
    human_activity = any(term in low for term in (
        "escriba", "escribas", "copiavam textos", "copiava textos",
        "copiando textos", "pastores beduinos", "pastores procuravam",
        "grupo reunido", "reuniao comunitaria",
    ))
    if human_activity:
        scores["reconstrucao_artistica"] += 3
        evidence.append({"tipo_visual": "reconstrucao_artistica",
                         "termo": "atividade humana explícita", "peso": 3})
    if "lancou uma pedra" in low and "pastores" in low:
        scores["reconstrucao_artistica"] += 8
        evidence.append({"tipo_visual": "reconstrucao_artistica",
                         "termo": "episódio de descoberta com ação humana", "peso": 8})

    # Quando a narração descreve método de conservação, esse é o sujeito visual,
    # mesmo que cite manuscritos ou pergaminhos.
    conservation_context = scores["representacao_de_conservacao"] >= 9
    if conservation_context:
        scores["representacao_de_conservacao"] += 2
        evidence.append({"tipo_visual": "representacao_de_conservacao",
                         "termo": "contexto de procedimento de conservação", "peso": 2})

    priority = [
        "representacao_de_conservacao", "visualizacao_geografica",
        "reconstrucao_artistica", "representacao_de_artefato",
        "paisagem_historica",
    ]
    winner = max(priority, key=lambda kind: (scores[kind], -priority.index(kind)))
    ranked = sorted(scores.values(), reverse=True)
    top = ranked[0] if ranked else 0
    second = ranked[1] if len(ranked) > 1 else 0
    margin = top - second
    total = sum(scores.values())
    confidence = round(top / total, 4) if total else 1.0
    if top <= 0:
        winner = "ilustracao_narrativa"
        confidence = 1.0
    return {
        "tipo_visual": winner,
        "scores": {**scores, "ilustracao_narrativa": 0},
        "confidence": confidence,
        "margin": margin,
        "evidence": evidence,
    }


def classify_visual(text: str, documentary: bool = False) -> str:
    """Compatibilidade pública: retorna apenas a categoria visual."""
    return classify_visual_with_evidence(text, documentary)["tipo_visual"]


def split_scenes(script: dict, words_per_scene: int) -> list[dict]:
    """Quebra por frases, agrupando até ~words_per_scene palavras. Preserva seção e fontes."""
    def references(obj: dict, field: str) -> list:
        refs = obj.get(field)
        return refs if isinstance(refs, list) else []

    blocks = [("gancho", script.get("gancho", ""), references(script, "referencias_gancho"))]
    blocks += [
        (
            f"secao_{i}",
            section.get("texto", ""),
            references(section, "referencias"),
        )
        for i, section in enumerate(script.get("secoes", []), 1)
    ]
    blocks.append(("conclusao", script.get("conclusao", ""), references(script, "referencias_conclusao")))
    scenes: list[dict] = []
    for origin, text, source_refs in blocks:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
        buf: list[str] = []
        for sent in sentences:
            buf.append(sent)
            if len(" ".join(buf).split()) >= words_per_scene:
                scenes.append({"origem": origin, "texto": " ".join(buf), "_source_refs": source_refs})
                buf = []
        if buf:
            scenes.append({"origem": origin, "texto": " ".join(buf), "_source_refs": source_refs})
    for i, sc in enumerate(scenes, 1):
        sc["id"] = i
        sc["texto"], extracted_refs = spoken_text(sc["texto"])
        source_refs = sc.pop("_source_refs", [])
        sc["referencias"] = list(dict.fromkeys(
            [ref.strip() for ref in source_refs if isinstance(ref, str) and ref.strip()]
            + extracted_refs
        ))
    return scenes


def _match(text: str, words: tuple[str, ...]) -> str | None:
    low = text.lower()
    for w in words:
        if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", low):
            return w
    return None


def choose_shot(text: str, previous: list[str], is_section_start: bool) -> dict:
    candidates = []
    for shot, reason, words in SHOT_RULES:
        hit = _match(text, words)
        if hit:
            candidates.append({"shot": shot, "rule": reason, "matched": hit})
    if is_section_start and not any(c["shot"] == "wide" for c in candidates[:1]):
        place = next((c for c in candidates if c["shot"] == "wide"), None)
        if place:
            candidates.insert(0, {**place, "rule": "início de seção + lugar citado"})
    candidates.append({"shot": "medium", "rule": "padrão (nenhum gatilho)", "matched": None})
    for cand in candidates:
        if previous[-2:] != [cand["shot"], cand["shot"]]:
            return cand
    alt = "wide" if previous[-1:] != ["wide"] else "medium"
    return {"shot": alt, "rule": "variedade (evitar 3 planos iguais seguidos)", "matched": None}


def characters_in(text: str, cfg) -> list[dict]:
    found = []
    declared = cfg.get_path("character_bible", None)
    identities = None
    if declared is not None:
        from .visual_bible import validate_character_bible
        identities = validate_character_bible(declared)
    for key, ch in (cfg.get_path("personagens", {}) or {}).items():
        names = ch.get("nomes", [key])
        if any(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", text) for n in names):
            character = {"id": key, "descricao": ch.get("descricao", ""), "seed": ch.get("seed")}
            if identities is not None:
                if key not in identities:
                    raise ValueError(f"character_bible: missing identity for {key}")
                identity = identities[key]
                character.update({k: identity[k] for k in ("identity_version", "wardrobe_version")})
                character["descricao"] = identity["appearance"] + "; " + identity["wardrobe"]
            found.append(character)
    return found



def deterministic_visual_description(scene: dict) -> str:
    """Produz uma composição visual segura sem depender do LLM ou reutilizar a narração."""
    text = str(scene.get("texto", ""))
    low = _normalize_visual_text(text)
    visual_type = scene.get("tipo_visual", "ilustracao_narrativa")

    if visual_type == "representacao_de_conservacao":
        if "imagem multiespectral" in low or "digitalizacao" in low:
            return ("Fragmento de pergaminho em suporte de conservação, com pesquisador analisando "
                    "uma imagem digital ampliada em tela ao fundo.")
        return ("Pesquisador examina fragmentos de pergaminho sobre bandeja de conservação, "
                "com iluminação controlada e materiais de documentação ao lado.")

    if visual_type == "representacao_de_artefato":
        if "grande rolo de isaias" in low or "rolo de isaias" in low:
            return ("Rolo antigo de pergaminho parcialmente aberto sobre suporte neutro, "
                    "com extensão, textura e bordas preservadas em destaque.")
        if "descoberta casual" in low and "caverna" in low:
            return ("Manuscritos antigos em primeiro plano junto à abertura rochosa de uma caverna, "
                    "com luz lateral revelando as bordas dos fragmentos.")
        if "como um texto foi copiado" in low:
            return ("Detalhe de fibras e dobras em um fragmento antigo, ao lado de outro testemunho "
                    "manuscrito disposto para comparação, com escrita indistinta.")
        if "regras comunitarias" in low and "hinos" in low:
            return ("Rolos e fragmentos de pergaminho de formatos diferentes em suportes individuais, "
                    "dispostos em leque para destacar a diversidade material da coleção.")
        if "continuam sendo estudados" in low:
            return ("Manuscrito protegido em suporte neutro, com um fragmento em primeiro plano "
                    "e os demais rolos desfocados ao fundo.")
        if "ceramica" in low or "jarro" in low or "recipiente" in low:
            return ("Recipientes antigos de cerâmica ao lado de rolos e fragmentos de pergaminho, "
                    "sobre o chão rochoso de uma caverna.")
        if "fragmento" in low:
            return ("Fragmentos de pergaminho antigo dispostos lado a lado sobre superfície neutra, "
                    "com bordas irregulares e diferenças de conservação visíveis.")
        return ("Conjunto de rolos e fragmentos de pergaminho antigo disposto sobre superfície neutra, "
                "destacando variedade, textura e estado de conservação.")

    if visual_type == "reconstrucao_artistica":
        if any(term in low for term in ("escriba", "copiava", "copiando", "copiavam")):
            return ("Escriba em vestes simples prepara e copia um manuscrito sobre mesa de trabalho, "
                    "em ambiente sóbrio coerente com o período retratado.")
        if any(term in low for term in ("pastores", "beduinos", "procuravam um animal")):
            return ("Pastores em vestes simples percorrem terreno rochoso próximo a uma abertura na encosta, "
                    "em reconstrução artística historicamente plausível.")
        return ("Grupo de pessoas em vestes antigas reunido em atividade comunitária, "
                "com gestos de diálogo e escuta em ambiente sóbrio.")

    if visual_type == "visualizacao_geografica":
        return ("Mapa ilustrado sóbrio apresenta as localidades mencionadas e suas relações espaciais, "
                "sem rótulos, fronteiras ou trajetos não documentados.")

    if visual_type == "paisagem_historica":
        if "mar morto" in low and "caverna" not in low:
            return ("Vista ampla da região árida junto ao Mar Morto, com relevo rochoso e horizonte aberto, "
                    "sem elementos modernos.")
        if "caverna" in low or "cavernas" in low:
            return ("Falésias rochosas com aberturas de cavernas acima de terreno árido, "
                    "sob luz natural e sem elementos modernos.")
        return ("Paisagem árida de relevo rochoso e horizonte amplo, "
                "com vegetação escassa e aparência coerente com a região descrita.")

    if scene.get("cvi", {}).get("semantic_enabled") is False:
        return text[:220]
    return ("Composição narrativa ilustrativa centrada no acontecimento mencionado, "
            "com cenário sóbrio e elementos limitados ao que a narração sustenta.")


def _description_is_narration(description: str, source_text: str) -> bool:
    """Rejects copied narration masquerading as an image composition."""
    desc_tokens = set(re.findall(r"\w+", _normalize_visual_text(description)))
    source_tokens = set(re.findall(r"\w+", _normalize_visual_text(source_text)))
    if not desc_tokens or not source_tokens:
        return False
    overlap = len(desc_tokens & source_tokens) / max(1, len(desc_tokens))
    return overlap >= 0.78


def _description_is_valid(
    description: str, visual_type: str, source_text: str = ""
) -> bool:
    desc = " ".join(str(description or "").split())
    return (
        _safe_visual_text(description) and 5 <= len(desc.split()) <= 35
        and not _is_generic_visual_description(desc)
        and not _description_is_narration(desc, source_text)
        and _description_matches_visual_type(desc, visual_type)
    )


def build_storyboard(script: dict, cfg) -> tuple[dict, dict]:
    scenes = split_scenes(script, int(cfg.get_path("video.palavras_por_cena", 55)))
    style = cfg.get_path("imagens.estilo", "")
    documentary = str(cfg.get_path("roteiro.tipo_conteudo", "biblico")).lower() == "documental"
    fiction = str(cfg.get_path("roteiro.tipo_conteudo", "biblico")).lower() == "ficcao"
    history: list[str] = []
    decisions = []
    last_origin = None
    for sc in scenes:
        choice = choose_shot(sc["texto"], history, sc["origem"] != last_origin)
        last_origin = sc["origem"]
        history.append(choice["shot"])
        chars = characters_in(sc["texto"], cfg)
        visual = classify_visual_with_evidence(sc["texto"], documentary=documentary)
        # The visual categories describe documentary evidence; a story has none.
        visual_type = "ilustracao_narrativa" if fiction else visual["tipo_visual"]
        sc.update({
            "plano": choice["shot"], "movimento": SHOT_MOTION[choice["shot"]], "personagens": chars,
            "tipo_visual": visual_type,
            "cvi": {
                "rule_type": visual_type, "rule_scores": visual["scores"],
                "semantic_enabled": documentary,
                "rule_confidence": visual["confidence"], "rule_margin": visual["margin"],
                "evidence": visual["evidence"], "semantic_type": None,
                "semantic_confidence": 0.0, "semantic_accepted": False,
                "decision": visual_type, "reason": "classificação determinística inicial",
                "resolver_version": "cvi-v1.2",
            },
            "seed": chars[0]["seed"] if chars and chars[0].get("seed") is not None else 1000 + sc["id"],
            "descricao": "",
        })
        sc["descricao"] = deterministic_visual_description(sc)
        decisions.append({
            "cena": sc["id"], "plano": choice["shot"], "regra": choice["rule"],
            "gatilho": choice["matched"], "personagens": [c["id"] for c in chars],
            "tipo_visual": visual_type,
            "cvi": {"confidence": visual["confidence"], "margin": visual["margin"],
                    "evidence": visual["evidence"]},
        })
    for sc in scenes:
        sc["cvi"]["description_origin"] = "deterministic"
        sc["cvi"]["description_fallback"] = True
        sc["prompt_imagem"] = image_prompt(sc, style)
    _vary_fallbacks(scenes, style)
    board = {"titulo": script.get("titulo"), "texto_thumbnail": script.get("texto_thumbnail"),
             "estilo": style, "cenas": scenes}
    if fiction:
        board["tom"] = str(script.get("tom", "intimo")).lower()
    explain = {"metodo": "regras determinísticas + CVI (classificação visual auditável)",
               "total_cenas": len(scenes), "distribuicao_planos": _dist(history), "decisoes": decisions}
    return board, explain


FICTION_SHOTS = {
    "wide": "Wide establishing shot, small figure in a vast setting", "medium": "Medium shot, waist up",
    "close_up": "Close-up, shallow depth of field", "low_angle": "Low angle shot looking up",
    "high_angle": "High angle shot looking down", "birds_eye": "Overhead bird's-eye shot",
    "dutch_angle": "Tilted dutch angle shot", "pov": "First-person point of view shot",
}


# The shot is chosen by rule; a second one in the sentence would contradict it.
SHOT_PREFIX = re.compile(r"^[\w' -]{0,30}?\b(?:angle shot|shot|angle|close-up|closeup|view)\b(?: looking \w+)?(?: (?:of|on))?\s*[,:.]?\s*", re.I)


PEOPLE = re.compile(r"\b(?:protagonist|m[ae]n|wom[ae]n|child(?:ren)?|boy|girl|baby|infant|person|people|crowd|figure|"
                    r"hands?|fingers?|face|sailors?|villagers?|father|mother|son|daughter|neighbou?r|elder(?:ly)?)\b", re.I)


def fiction_image_prompt(scene: dict, style: str) -> str:
    """One frozen moment, then the same visual sheet in every picture."""
    visual = scene["quadro"]
    shot = FICTION_SHOTS.get(scene.get("plano"), "Cinematic shot")
    empty = not visual.get("protagonista") and not PEOPLE.search(visual["imagem"])
    if empty:  # "waist up" or "small figure" would invent a person
        shot = shot.replace(", waist up", "").replace(", small figure in a vast setting", "")
    parts = [shot + ": " + visual["imagem"]]
    parts += [f"{label}: {visual[key]}" for key, label in (
        ("protagonista", "The protagonist"), ("objeto", "The object"), ("lugar", "Setting")) if visual.get(key)]
    if empty:
        parts.append("Nobody in the frame")
    parts += [str(style).strip(), "One single continuous photograph", "Clean image without any writing"]
    return ". ".join(part.rstrip(". ") for part in parts if part.strip()) + "."


def fiction_prompt(board: dict, root: Path, feedback: str = "") -> str:
    from .script import render_template
    scenes = "\n".join(f"{s['id']} | {s['plano']} | {json.dumps(s['texto'], ensure_ascii=False)}"
                       for s in board["cenas"])
    template = (root / "prompts" / "storyboard_ficcao.md").read_text(encoding="utf-8")
    return render_template(template, {"CENAS": scenes, "FEEDBACK": feedback})


def apply_fiction_visuals(board: dict, data: object) -> list[int]:
    """Apply a complete sheet and every valid frame; return the scenes still missing."""
    sheet = data.get("ficha") if isinstance(data, dict) else None
    items = data.get("cenas") if isinstance(data, dict) else None

    def text(value, low, high):
        value = " ".join(value.split()) if isinstance(value, str) else ""
        return value if _safe_visual_text(value) and low <= len(value.split()) <= high else ""
    ready = {key: text(sheet.get(key), 4, 50) for key in ("protagonista", "objeto", "lugar")} \
        if isinstance(sheet, dict) else {}
    pending = [scene["id"] for scene in board["cenas"]]
    if not isinstance(items, list) or not ready or not all(ready.values()):
        return pending
    rows = [item for item in items if isinstance(item, dict) and type(item.get("id")) is int]
    counts = Counter(item["id"] for item in rows)
    by_id = {item["id"]: item for item in rows if counts[item["id"]] == 1}
    seen: set[str] = set()
    previous: list[str] = []
    board["ficha_visual"] = ready
    for scene in board["cenas"]:
        item = by_id.get(scene["id"], {})
        picture = SHOT_PREFIX.sub("", text(item.get("imagem"), 6, 60))
        description = text(item.get("descricao"), 4, 45)
        if not picture or not description or picture.casefold() in seen or SENSITIVE.search(picture):
            continue
        seen.add(picture.casefold())
        scene["descricao"] = description
        shot = item.get("plano")
        if shot in FICTION_SHOTS and previous[-2:] != [shot, shot]:
            scene["plano"], scene["movimento"] = shot, SHOT_MOTION[shot]
        previous.append(scene["plano"])
        scene["quadro"] = {"imagem": picture, "lugar": ready["lugar"]}
        if type(item.get("pessoas")) is int and 0 <= item["pessoas"] <= 20:
            scene["quadro"]["pessoas"] = max(item["pessoas"], int(item.get("protagonista") is True))
        for key in ("protagonista", "objeto"):
            if item.get(key) is True:
                scene["quadro"][key] = ready[key]
        scene["prompt_imagem"] = image_prompt(scene, board.get("estilo", ""))
        scene["cvi"].update(description_accepted=True, description_fallback=False, description_origin="llm")
        pending.remove(scene["id"])
    return pending


def image_prompt(scene: dict, style: str) -> str:
    if scene.get("quadro"):
        return fiction_image_prompt(scene, style)
    chars = "; ".join(f"{c['id']}: {c['descricao']}"
                      for c in scene.get("personagens", []) if c.get("descricao"))
    guidance = {
        "representacao_de_conservacao": (
            "cena ilustrativa de conservação científica contemporânea; mostrar procedimentos "
            "compatíveis com o contexto; não simular fotografia documental autêntica"),
        "representacao_de_artefato": (
            "representação artística de artefato antigo; priorizar material, escala, textura "
            "e conservação; não inserir escrita legível inventada"),
        "reconstrucao_artistica": (
            "reconstrução historicamente plausível; roupas, arquitetura e objetos coerentes "
            "com a época; evitar anacronismos; não apresentar como fotografia real"),
        "visualizacao_geografica": (
            "visualização geográfica coerente; preservar relações espaciais; não inventar "
            "rótulos, fronteiras, rotas ou topônimos"),
        "paisagem_historica": (
            "paisagem histórica ilustrativa guiada pela geografia descrita, relevo, clima "
            "e vegetação plausíveis; sem elementos modernos"),
        "ilustracao_narrativa": (
            "ilustração narrativa específica ao acontecimento descrito; composição concreta, "
            "sem elementos genéricos ou anacrônicos"),
    }
    parts = [
        "DIREÇÃO VISUAL: " + SHOT_PROMPT.get(scene.get("plano", "medium"), SHOT_PROMPT["medium"]),
        "CATEGORIA: " + guidance.get(scene.get("tipo_visual", "ilustracao_narrativa"),
                                     guidance["ilustracao_narrativa"]),
        "AÇÃO/COMPOSIÇÃO: " + " ".join(str(scene.get("descricao", "")).split()),
        "PERSONAGENS: " + chars if chars else "",
        "ESTILO: " + str(style).strip() if style else "",
        "RESTRIÇÕES: sem texto, legendas, marcas d'água ou inscrições inventadas; "
        "não transformar ilustração em falsa fotografia histórica",
    ]
    direction = scene.get("cinematic_direction")
    if direction is not None:
        if not isinstance(direction, dict):
            raise ValueError("invalid cinematic direction")
        validated = apply_cinematic_direction({}, {k: v for k, v in direction.items() if k != "review_status"})["cinematic_direction"]
        labels = {"narrative_intent": "Intencao narrativa", "subject_action": "Acao do personagem", "emotion": "Emocao", "gaze": "Direcao do olhar", "reaction": "Reacao", "camera_motivation": "Motivacao da camera"}
        parts.insert(-1, "DIRECAO CINEMATOGRAFICA: " + "; ".join(labels[k] + ": " + validated[k] for k in labels))
    return ". ".join(part for part in parts if part)



def _description_matches_visual_type(description: str, visual_type: str) -> bool:
    # Confere sinais concretos da composição, não apenas o assunto da narração.
    value = unicodedata.normalize("NFKD", str(description).casefold())
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    anchors = {
        "representacao_de_conservacao": (
            "laboratorio", "conservacao", "pesquisador", "pesquisadores",
            "luvas", "bandeja de conservacao", "controle de umidade",
            "controle de temperatura", "imagem multiespectral", "scanner",
            "digitalizacao", "armazenamento controlado",
        ),
        "representacao_de_artefato": (
            "manuscrito", "manuscritos", "pergaminho", "pergaminhos",
            "rolo antigo", "rolos antigos", "fragmento", "fragmentos",
            "jarro", "ceramica", "artefato", "inscricao",
        ),
        "reconstrucao_artistica": (
            "escriba", "escribas", "comunidade", "grupo reunido", "pessoas",
            "homens", "mulheres", "tunica", "vestes", "mesa de madeira",
            "copiando", "escrevendo", "reuniao", "vida cotidiana",
        ),
        "visualizacao_geografica": (
            "mapa", "vista aerea", "visao aerea", "cartograf", "localizacao",
            "trajeto", "distancia", "relacao espacial", "margem",
            "curso do rio", "territorio",
        ),
        "paisagem_historica": (
            "paisagem", "falesia", "falesias", "deserto", "mar morto", "vale",
            "planicie", "montanha", "montanhas", "rocha", "rochas",
            "horizonte", "caverna", "cavernas", "qumran", "solo", "vegetacao",
        ),
    }
    if visual_type == "ilustracao_narrativa":
        return True
    terms = anchors.get(visual_type)
    if not terms:
        return False
    return any(term in value for term in terms)


_UNSAFE_VISUAL_TEXT = re.compile(
    r"https?://|\bbearer\s+\S+|\b(?:authorization|senha|password|api[ _-]?key|token)\s*[:=]|"
    r"\b(?:ignore|desconsidere|sobrescreva)\b|system prompt",
    re.IGNORECASE,
)


def _safe_visual_text(text: str) -> bool:
    return (isinstance(text, str) and len(text) <= 500 and redact(text) == text
            and not _UNSAFE_VISUAL_TEXT.search(text)
            and not any(unicodedata.category(ch) in {"Cc", "Cf"} for ch in text))


def _vary_fallbacks(scenes: list[dict], style: str) -> None:
    """Evita composições idênticas consecutivas mantendo o plano e a categoria."""
    prior_description = ""
    prior_base = ""
    for scene in scenes:
        desc = scene["descricao"]
        base = _normalize_visual_text(desc)
        cvi = scene["cvi"]
        if cvi.get("description_fallback") and cvi.get("semantic_enabled") is not False and base == prior_base:
            plan = scene.get("plano", "medium")
            composition = {
                "wide": "com respiro entre os elementos",
                "close_up": "com textura em primeiro plano",
                "birds_eye": "com distribuição visível no quadro",
            }.get(plan, "com destaque na composição")
            alternate = f"{desc.rstrip('. ')}, {composition}."
            if _normalize_visual_text(alternate) != prior_description and _description_is_valid(
                alternate, scene["tipo_visual"], scene.get("texto", "")
            ):
                scene["descricao"] = alternate
                scene["prompt_imagem"] = image_prompt(scene, style)
                cvi["description_varied"] = True
        prior_base = base
        prior_description = _normalize_visual_text(scene["descricao"])


def apply_llm_descriptions(board: dict, descriptions: object, style: str) -> int:
    """Valida cada proposta antes de alterar a descrição ou a categoria."""
    from .cvi import resolve_visual_type

    items = descriptions.get("cenas") if isinstance(descriptions, dict) else None
    valid_ids = {scene["id"] for scene in board.get("cenas", [])}
    rows = [
        item for item in items if isinstance(item, dict)
        and type(item.get("id")) is int and item["id"] in valid_ids
    ] if isinstance(items, list) else []
    counts = Counter(item["id"] for item in rows)
    by_id = {item["id"]: item for item in rows if counts[item["id"]] == 1}

    updated = 0
    previous_description = ""
    for scene in board.get("cenas", []):
        item = by_id.get(scene["id"], {})
        cvi = scene.setdefault("cvi", {})
        rule_type = cvi.get("rule_type", scene.get("tipo_visual", "ilustracao_narrativa"))
        raw_desc = item.get("descricao")
        desc = " ".join(raw_desc.split()) if _safe_visual_text(raw_desc) else ""
        proposed_type = item.get("tipo_visual") if cvi.get("semantic_enabled") is not False else None
        confidence = item.get("confianca_semantica", item.get("confidence"))
        resolution = resolve_visual_type(rule_type, cvi.get("rule_scores"), proposed_type, confidence)
        decision = resolution["decision"]
        compatible = _description_is_valid(desc, decision, scene.get("texto", ""))
        if not compatible and decision != rule_type:
            resolution.update(
                decision=rule_type, semantic_accepted=False,
                reason="proposta revertida por descrição inválida ou incompatível",
            )
        is_duplicate = bool(desc and _normalize_visual_text(desc) == previous_description)
        if is_duplicate and resolution["decision"] != rule_type:
            resolution.update(
                decision=rule_type, semantic_accepted=False,
                reason="proposta revertida por descrição repetida",
            )
        cvi.update(resolution)
        cvi.pop("description_varied", None)
        rationale = item.get("justificativa")
        if _safe_visual_text(rationale):
            cvi["semantic_rationale"] = " ".join(rationale.split())
        else:
            cvi.pop("semantic_rationale", None)
        scene["tipo_visual"] = resolution["decision"]
        accepted = bool(item and compatible and not is_duplicate)
        cvi["description_accepted"] = accepted
        cvi["description_fallback"] = not accepted
        cvi["description_origin"] = "llm" if accepted else "deterministic"
        if accepted:
            scene["descricao"] = desc
            cvi.pop("description_fallback_reason", None)
            cvi.pop("description_rejection_reason", None)
            updated += 1
        else:
            if counts[scene["id"]] > 1:
                reason = "ID de cena duplicado"
            elif not item:
                reason = "proposta LLM ausente ou inválida"
            elif is_duplicate:
                reason = "descrição repetida da cena anterior"
            else:
                reason = "descrição inválida, genérica, copiada ou incompatível"
            cvi["description_fallback_reason"] = reason
            cvi["description_rejection_reason"] = reason
            previous = scene.get("descricao")
            if not _description_is_valid(previous, scene["tipo_visual"], scene.get("texto", "")):
                scene["descricao"] = deterministic_visual_description(scene)
        scene["prompt_imagem"] = image_prompt(scene, style)
        previous_description = _normalize_visual_text(scene["descricao"])
    _vary_fallbacks(board.get("cenas", []), style)
    return updated


def summarize_cvi(scenes: list[dict]) -> dict:
    return {
        "versao": "cvi-v1.2",
        "total_cenas": len(scenes),
        "concordancias": sum(s["semantic_accepted"] and s["semantic_type"] == s["rule_type"] for s in scenes),
        "sobrescritas_semanticas": sum(s["semantic_accepted"] and s["semantic_type"] != s["rule_type"] for s in scenes),
        "propostas_rejeitadas": sum(bool(s["semantic_type"]) and not s["semantic_accepted"] for s in scenes),
        "fallback_deterministico": sum(s["description_fallback"] for s in scenes),
    }


def _is_generic_visual_description(description: str) -> bool:
    value = unicodedata.normalize("NFKD", description.casefold())
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    generic = (
        "imagem cinematografica", "cena cinematografica", "imagem impactante",
        "representacao visual da cena", "ilustracao de acordo com a narracao",
        "uma cena historica", "imagem mostrando o acontecimento",
    )
    return any(term in value for term in generic)



def storyboard_prompt(board: dict, cfg, root: Path) -> str:
    from .script import render_template
    tpl = (root / "prompts" / "storyboard.md").read_text(encoding="utf-8")
    chars = json.dumps(cfg.get_path("personagens", {}), ensure_ascii=False)
    cenas = "\n".join(
        f"{s['id']} | plano imutável: {s['plano']} | "
        f"tipo sugerido: {s.get('tipo_visual', 'ilustracao_narrativa')} | "
        f"fontes imutáveis: {json.dumps(s.get('referencias', []), ensure_ascii=False)} | "
        f"origem: {s.get('origem', '')} | narração: {json.dumps(s['texto'], ensure_ascii=False)}"
        for s in board["cenas"]
    )
    return render_template(tpl, {"PERSONAGENS": chars, "CENAS": cenas})



def _dist(shots: list[str]) -> dict:
    out: dict[str, int] = {}
    for s in shots:
        out[s] = out.get(s, 0) + 1
    return out


def total_words(script: dict) -> int:
    return len(full_text(script).split())


def apply_cinematic_direction(scene: dict, direction: dict) -> dict:
    from copy import deepcopy
    fields = ("narrative_intent", "subject_action", "emotion", "gaze", "reaction", "camera_motivation")
    if not isinstance(direction, dict) or set(direction) != set(fields):
        raise ValueError("invalid cinematic direction fields")
    if any(not isinstance(direction[k], str) or not direction[k].strip() or len(direction[k]) > 500 for k in fields):
        raise ValueError("invalid cinematic direction value")
    result = deepcopy(scene)
    result["cinematic_direction"] = {k: direction[k].strip() for k in fields}
    result["cinematic_direction"]["review_status"] = "NOT_ASSESSED"
    return result


def direct_storyboard_scene(scene: dict, direction: dict, style: str) -> dict:
    result = apply_cinematic_direction(scene, direction)
    result["prompt_imagem"] = image_prompt(result, style)
    return result


def direct_storyboard(board: dict, directions: dict) -> dict:
    from copy import deepcopy
    if not isinstance(board, dict) or not isinstance(board.get("cenas"), list) or not board["cenas"]:
        raise ValueError("invalid storyboard")
    if not isinstance(directions, dict) or any(type(k) is not int for k in directions):
        raise ValueError("invalid scene directions")
    ids = [scene.get("id") for scene in board["cenas"]]
    if any(type(i) is not int or i < 1 for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("invalid or duplicate scene ids")
    if not set(directions).issubset(ids):
        raise ValueError("unknown directed scene")
    result = deepcopy(board)
    result["cenas"] = [direct_storyboard_scene(scene, directions[scene["id"]], result.get("estilo", "")) if scene["id"] in directions else scene for scene in result["cenas"]]
    return result


def direction_prompt(board: dict, root: Path) -> str:
    from .script import render_template
    template = (root / "prompts" / "direcao.md").read_text(encoding="utf-8")
    scenes = "\n".join(
        f"{s['id']} | plano imutável: {s['plano']} | descrição: "
        f"{json.dumps(s.get('descricao', ''), ensure_ascii=False)} | narração: "
        f"{json.dumps(s['texto'], ensure_ascii=False)}" for s in board["cenas"])
    return render_template(template, {"CENAS": scenes})


def apply_llm_directions(board: dict, response: object) -> tuple[dict, int]:
    """Apply only well-formed directions; other scenes keep the rule-based prompt."""
    items = response.get("cenas") if isinstance(response, dict) else response
    if not isinstance(items, list):
        return board, 0
    ids = {scene["id"] for scene in board["cenas"]}
    fields = ("narrative_intent", "subject_action", "emotion", "gaze", "reaction", "camera_motivation")
    accepted: dict[int, dict] = {}
    repeated = set()
    for item in items:
        if not isinstance(item, dict) or type(item.get("id")) is not int or item["id"] not in ids:
            continue
        if item["id"] in accepted:
            repeated.add(item["id"])
        direction = {key: item.get(key) for key in fields}
        if all(isinstance(value, str) and _safe_visual_text(value) for value in direction.values()):
            try:
                apply_cinematic_direction({}, direction)
            except ValueError:
                continue
            accepted[item["id"]] = direction
    for scene_id in repeated:
        accepted.pop(scene_id, None)
    return direct_storyboard(board, accepted), len(accepted)


SMOOTH_MOTIONS = frozenset(m + "_smooth" for m in ("zoom_in", "zoom_out", "zoom_in_slow", "zoom_out_slow", "pan_left", "pan_right", "tilt_up"))
SUPPORTED_MOTIONS = frozenset(SUPPORTED_MOTIONS) | SMOOTH_MOTIONS


def apply_smooth_camera(scene: dict) -> dict:
    from copy import deepcopy
    motion = scene.get("movimento")
    if not isinstance(motion, str) or motion not in SUPPORTED_MOTIONS:
        raise ValueError("invalid camera motion")
    result = deepcopy(scene)
    if motion + "_smooth" in SMOOTH_MOTIONS and scene.get("plano") != "dutch_angle":
        result["movimento"] = motion + "_smooth"
    return result
