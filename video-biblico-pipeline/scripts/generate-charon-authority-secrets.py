"""Generate separate local client tokens and Cloudflare SHA-256 secrets.

The generated files are ignored by Git. Token values are never printed to stdout.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import secrets
import sys


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera credenciais locais para a autoridade Charon.")
    parser.add_argument("--reviewer-id", required=True, help="Identificador exato usado no registro de aprovação Charon.")
    args = parser.parse_args()
    reviewer = args.reviewer_id.strip()
    if not reviewer or len(reviewer) > 120:
        parser.error("--reviewer-id deve conter de 1 a 120 caracteres.")
    local_path = ROOT / ".env.authority.local"
    secrets_path = ROOT / "authority-worker" / ".authority-secrets.json"
    if local_path.exists() or secrets_path.exists():
        print("Recusado: arquivo de credenciais já existe. Não sobrescrevi tokens anteriores.", file=sys.stderr)
        return 1

    app_token = secrets.token_urlsafe(48)
    reviewer_token = secrets.token_urlsafe(48)
    cloudflare = {
        "APP_TOKEN_SHA256": hashlib.sha256(app_token.encode()).hexdigest(),
        "REVIEWER_TOKEN_SHA256": hashlib.sha256(reviewer_token.encode()).hexdigest(),
        "REVIEWER_ID": reviewer,
    }
    local = (
        "BIBLR_VOICE_AUTHORITY_URL=\n"
        f"BIBLR_VOICE_AUTHORITY_TOKEN={app_token}\n"
        f"BIBLR_VOICE_REVIEWER_TOKEN={reviewer_token}\n"
        "BIBLR_VOICE_AUTHORITY_TIMEOUT=20\n"
    )
    secrets_path.write_text(json.dumps(cloudflare, indent=2) + "\n", encoding="utf-8")
    local_path.write_text(local, encoding="utf-8")
    print("Credenciais geradas em arquivos locais ignorados pelo Git.")
    print("1. Faça deploy do Worker e preencha BIBLR_VOICE_AUTHORITY_URL em .env.authority.local.")
    print("2. Execute wrangler secret bulk .authority-secrets.json na pasta authority-worker.")
    print("3. Copie as quatro linhas de .env.authority.local para o .env local do Biblr.")
    print("Os valores dos tokens não foram exibidos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
