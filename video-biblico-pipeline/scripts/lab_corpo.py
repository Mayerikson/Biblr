"""Laboratório, fora da main: redesenha só a cena 6 do gato pelo caminho novo do motor. Uma imagem, nenhum vídeo."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vbp.motor import cenas, corpo  # noqa: E402

out, count = Path("ver"), []
out.mkdir()


def body(path):
    count.append(1)
    (out / f"desenho-{len(count)}.png").write_bytes(path.read_bytes())
    return corpo.conferir(path)


got = cenas.draw(json.loads(Path("pasta/roteiro.json").read_text(encoding="utf-8")), 5, out, body=body)
got["igual_ao_do_video"] = [p.name for p in sorted(out.glob("desenho-*.png")) if p.read_bytes() == Path("cenas/trecho-05.png").read_bytes()]
(out / "resultado.json").write_text(json.dumps(got, ensure_ascii=False, indent=1), encoding="utf-8")
print(got["aprovada"], corpo.defeito(got) or "sem defeito", got["igual_ao_do_video"])
