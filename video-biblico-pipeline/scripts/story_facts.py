#!/usr/bin/env python3
"""Confere lista de fatos, versículos guardados e roteiro. Sem rede e sem modelo.

    python scripts/story_facts.py fatos.json --versiculos versiculos.json [--roteiro roteiro.json]
Sai com 1 se algum fato não conferir, não puder ser verificado, ou se o roteiro for recusado.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vbp import story_facts as facts  # noqa: E402

RATES = (140, 120, 110)


def report(spec: dict, source: dict | None, script: dict | None) -> tuple[list[str], bool]:
    out, ok = [], True
    if source is not None:
        for row in facts.check_verses(spec, source):
            ok &= row["resultado"] == "CONFERE"
            gaps = "; ".join(f"{k}: {', '.join(v)}" for k, v in row["falta"].items() if v)
            out.append(f"{row['fato']} | {', '.join(row['versiculos'])} | {' e '.join(row['falta'])} | "
                       f"{source.get('consulta')} | {row['resultado']}{' | ' + gaps if gaps else ''}")
        blocked = facts.check_sources(source)
        ok &= not blocked
        out.append("rotas consultadas: " + ("permitidas pelo robots.txt" if not blocked else "; ".join(blocked)))
        ordered = facts.check_order(spec)
        ok &= ordered
        out.append(f"ordem dos versículos: {'CONFERE' if ordered else 'NAO_CONFERE'}")
    if script is not None:
        errors = facts.check(script, spec)
        if source is not None and not errors:
            errors = facts.check_names(script, spec, source)
        ok &= not errors
        out.append("roteiro: " + ("sem divergência com os fatos" if not errors else "RECUSADO\n- " + "\n- ".join(errors)))
        if isinstance(script.get("frases"), list) and not errors:
            total = sum(len(facts.words(x["texto"])) for x in script["frases"])
            out.append(f"{total} palavras; estimativa: " + ", ".join(f"{total * 60 / r:.0f} s a {r}/min" for r in RATES))
    return out, bool(ok)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("fatos", type=Path)
    parser.add_argument("--versiculos", type=Path)
    parser.add_argument("--roteiro", type=Path)
    args = parser.parse_args(argv)

    def read(path: Path | None) -> dict | None:
        return json.loads(path.read_text(encoding="utf-8")) if path else None
    lines, ok = report(facts.load(args.fatos), read(args.versiculos), read(args.roteiro))
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
