"""Revisor do motor: reprova animal errado, troca de personagem, câmera tremida e excesso de imagem parada. Roda antes da montagem e serve também para um dossiê pronto.

O animal é conferido três vezes: no tema, no título e na descrição do arquivo, e por um olhar "cego", em que a IA diz que bicho vê
sem saber o que era esperado. Em 30/12/2026 um guepardo entrou num vídeo de gato porque a pergunta já trazia a resposta esperada.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from .firme import MAX_TREMIDO, tremido

# nome: palavras em português, inglês e gênero científico. Plural simples entra sozinho.
BICHOS = {
    "gato": "gato gata gatinho gatinha felino-domestico cat kitten kitty tabby felis-catus felis-silvestris-catus house-cat domestic-cat",
    "guepardo": "guepardo chita cheetah acinonyx", "leao": "leao leoa lion lioness panthera-leo", "tigre": "tigre tiger panthera-tigris", "onca": "onca onca-pintada jaguar panthera-onca",
    "leopardo": "leopardo leopard panthera-pardus snow-leopard", "puma": "puma suçuarana cougar mountain-lion", "lince": "lince lynx bobcat caracal", "gato-selvagem": "serval ocelot jaguatirica wildcat margay gato-do-mato",
    "cachorro": "cachorro cachorra cao filhote-de-cao dog puppy canis-lupus-familiaris", "lobo": "lobo wolf coyote canis-lupus", "raposa": "raposa fox vulpes", "urso": "urso bear ursus", "panda": "panda ailuropoda",
    "cavalo": "cavalo egua horse pony equus-ferus", "zebra": "zebra", "vaca": "vaca boi touro cow cattle bull bos-taurus", "porco": "porco javali pig boar", "ovelha": "ovelha carneiro sheep lamb", "cabra": "cabra bode goat",
    "coelho": "coelho lebre rabbit hare bunny", "rato": "rato camundongo hamster rat mouse", "esquilo": "esquilo squirrel chipmunk", "capivara": "capivara capybara", "preguica": "bicho-preguica sloth", "macaco": "macaco monkey baboon macaque",
    "gorila": "gorila chimpanze orangotango gorilla chimpanzee orangutan", "elefante": "elefante elephant loxodonta elephas", "girafa": "girafa giraffe", "hipopotamo": "hipopotamo hippo hippopotamus", "rinoceronte": "rinoceronte rhino rhinoceros",
    "canguru": "canguru kangaroo wallaby", "morcego": "morcego bat", "baleia": "baleia whale", "golfinho": "golfinho dolphin porpoise", "foca": "foca seal walrus morsa", "tubarao": "tubarao shark", "raia": "arraia stingray manta-ray",
    "polvo": "polvo octopus", "lula": "lula squid cuttlefish", "agua-viva": "agua-viva medusa jellyfish", "tartaruga": "tartaruga jabuti turtle tortoise", "crocodilo": "crocodilo jacare crocodile alligator caiman", "cobra": "cobra serpente jiboia snake python cobra",
    "lagarto": "lagarto iguana lizard gecko", "camaleao": "camaleao chameleon", "sapo": "sapo ra perereca frog toad", "coruja": "coruja owl", "aguia": "aguia gaviao falcao eagle hawk falcon", "corvo": "corvo crow raven", "pinguim": "pinguim penguin",
    "flamingo": "flamingo phoenicopterus", "pato": "pato ganso cisne duck goose swan", "galinha": "galinha galo pintinho chicken hen rooster", "papagaio": "papagaio arara periquito parrot macaw parakeet", "beija-flor": "beija-flor colibri hummingbird",
    "abelha": "abelha bee honeybee", "formiga": "formiga ant", "borboleta": "borboleta mariposa butterfly moth", "aranha": "aranha spider", "caranguejo": "caranguejo siri crab", "camarao": "camarao shrimp prawn", "peixe": "peixe fish",
}
# Expressões que contêm o nome de um bicho e não são ele.
FALSOS = ("sea lion", "leao marinho", "leoes marinho", "cat's eye", "cats eye", "catfish", "cat tail", "caterpillar", "dog days", "bull's eye", "hot dog", "nebula", "crab nebula", "horsepower")
MAX_PARADO = .40          # parte do vídeo que pode ser imagem parada
MAX_PARADO_SEGUIDO = 6.0  # segundos seguidos sem filmagem
MIN_MOVIMENTO = .35       # diferença média entre quadros (0 a 255) para um arquivo de vídeo contar como filmagem


def simples(text: object) -> str:
    plain = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    return " " + re.sub(r"[^a-z0-9]+", " ", plain).strip() + " "


def bichos(text: object) -> set[str]:
    """Animais citados num texto, em português ou inglês."""
    plain = simples(text)
    found = {"foca"} if re.search(r" (sea lions?|leao marinho|leoes marinhos) ", plain) else set()
    for false in FALSOS:
        plain = re.sub(rf"(?<= ){re.escape(simples(false).strip())}s?(?= )", " ", plain)
    for name, words in BICHOS.items():
        for word in words.split():
            term = simples(word.replace("-", " ")).strip()
            if re.search(rf" {re.escape(term)}(s|es)? ", plain):
                found.add(name)
    if "gato-selvagem" in found or found & {"guepardo", "leao", "tigre", "onca", "leopardo", "puma", "lince"}:
        # "wild cat", "big cat" e "gato selvagem" não são gato de casa
        if re.search(r" (wild|big|large|selvagem|grande) (cat|cats|felino)s? | (gato|gatos) selvage(m|ns) ", plain) and not re.search(r" (domestic|house|pet) cats? | gatos? domesticos? ", plain):
            found.discard("gato")
    elif re.search(r" (wild|big) cats? ", plain):
        found = (found - {"gato"}) | {"gato-selvagem"}
    return found


def assunto(script: dict) -> set[str]:
    """O animal do vídeo vem do tema; se o tema não cita nenhum, do título. Tema sem animal desliga só essa conferência."""
    return bichos(script.get("tema")) or bichos(script.get("titulo"))


def animal_errado(wanted: set[str], *texts: object) -> set[str]:
    """Outros animais citados sem o esperado. Vazio quando está certo ou quando o texto não diz."""
    seen = bichos(" . ".join(str(t or "") for t in texts))
    return seen if wanted and seen and not seen & wanted else set()


def olhar_cego(image: Path, ask, picture) -> dict:
    """A pergunta não conta o que era esperado, para não induzir a resposta."""
    answer = ask("Name every animal clearly visible in this picture. Be specific about the species: a domestic cat, a cheetah, a serval and a lion are different animals; look at body shape, coat pattern, size and place. "
                 "Answer JSON only: {\"animals\": [\"common English name\"], \"sure\": true or false}. Use an empty list if there is no animal.", 0, [picture(image)])
    names = [str(a) for a in answer.get("animals", [])] if isinstance(answer, dict) and isinstance(answer.get("animals"), list) else []
    return {"animais": names, "certeza": bool(isinstance(answer, dict) and answer.get("sure") is True)}


def conferir_cena(wanted: set[str], row: dict, view: dict | None = None, blind: dict | None = None) -> str:
    """Motivo da recusa de uma cena, ou vazio. Texto do arquivo e dos dois olhares valem; o texto do arquivo pesa sozinho."""
    wrong = animal_errado(wanted, row.get("titulo"), row.get("descricao"))
    if wrong:
        return f"o arquivo diz {', '.join(sorted(wrong))}, e o vídeo é de {', '.join(sorted(wanted))}"
    if view and (wrong := animal_errado(wanted, view.get("shows"))):
        return f"a imagem mostra {', '.join(sorted(wrong))}"
    if blind and blind.get("animais") and (wrong := animal_errado(wanted, *blind["animais"])):
        return f"no olhar cego, a imagem é de {', '.join(sorted(wrong))}"
    return ""


def movimento(path: Path) -> float:
    """Diferença média entre quadros próximos. Foto virada em vídeo dá perto de zero."""
    import cv2
    import numpy as np
    clip, last, diffs, n = cv2.VideoCapture(str(path)), None, [], 0
    while True:
        ok, image = clip.read()
        if not ok:
            break
        if n % 5 == 0:
            small = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(image, (320, 180)), cv2.COLOR_BGR2GRAY), (3, 3), 0).astype(np.float32)
            if last is not None:
                diffs.append(float(np.abs(small - last).mean()))
            last = small
        n += 1
    clip.release()
    return round(float(np.median(diffs)), 3) if diffs else 0.0


def revisar(script: dict, scenes: list[dict], seconds: list[float], folder: Path | None = None) -> dict:
    """Parecer do vídeo inteiro. "aprovado" falso traz todos os motivos."""
    wanted, reasons, rows, still_run, worst = assunto(script), [], [], 0.0, 0.0
    cast = next((s["elenco"] for s in scenes if s.get("elenco")), None)   # só no modo de um animal só
    for n, (scene, length) in enumerate(zip(scenes, seconds, strict=True), 1):
        looked = next((o for o in scene.get("olhadas", []) if o.get("id") == scene.get("id")), {})
        problem = conferir_cena(wanted, scene, looked.get("visto") if scene.get("origem") == "acervo" else None, scene.get("cego") or looked.get("cego"))
        moving, shake, filmed = None, None, scene.get("tipo") == "video"
        if filmed and folder and (folder / scene["arquivo"]).is_file():
            moving = movimento(folder / scene["arquivo"])
            filmed = moving >= MIN_MOVIMENTO
            shake = tremido(folder / scene["arquivo"])
        still_run = 0.0 if filmed else still_run + length
        worst = max(worst, still_run)
        rows.append({"cena": n, "segundos": round(length, 2), "filmagem": filmed, "movimento": moving, "tremido": shake, "animal_errado": problem})
        if problem:
            reasons.append(f"cena {n}: {problem}")
        if cast and scene.get("elenco") != cast:
            reasons.append(f"cena {n}: não é o mesmo animal das outras")
        if shake is not None and shake > MAX_TREMIDO:
            reasons.append(f"cena {n}: câmera tremida ({shake}; o limite é {MAX_TREMIDO:.0f})")
    total = sum(seconds) or 1.0
    still = sum(r["segundos"] for r in rows if not r["filmagem"]) / total
    if still > MAX_PARADO:
        reasons.append(f"imagem parada em {still:.0%} do vídeo; o limite é {MAX_PARADO:.0%}")
    if worst > MAX_PARADO_SEGUIDO:
        reasons.append(f"{worst:.1f} s seguidos sem filmagem; o limite é {MAX_PARADO_SEGUIDO:.0f} s")
    return {"aprovado": not reasons, "assunto": sorted(wanted), "parado": round(still, 3), "maior_trecho_parado_s": round(worst, 2), "motivos": reasons, "cenas": rows}
