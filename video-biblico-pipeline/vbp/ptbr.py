"""Detects Portuguese words that are always written with an accent."""
import re

_WORDS = frozenset("""nao entao voce voces tambem alem ninguem alguem porem atraves estao sao
serao ja apos tres mao maos pao paes irmao irmaos irma cristao cristaos unico unica ultimo
ultima proximo proxima seculo seculos possivel impossivel dificil facil agua ceu ceus familia
proprio propria varios varias necessario silencio misterio""".split())
_ENDING = re.compile(r"\w{2,}(?:cao|coes|soes)")
_NAMES = frozenset({"macao", "curacao"})


def missing_accents(text: str) -> list[str]:
    found = []
    for word in re.findall(r"\w+", text):
        low = word.lower()
        if low in _NAMES or low in found:
            continue
        if low in _WORDS or _ENDING.fullmatch(low):
            found.append(low)
    return found
