"""Procura segredo em texto no repositório. Nunca imprime o valor encontrado.

Uso: python scripts/varrer_segredos.py <raiz>   (sai 1 se houver achado)
"""

import re
import sys
from pathlib import Path
from typing import NamedTuple

PASTAS_IGNORADAS = {".git", ".venv", "node_modules", ".superpowers", "__pycache__", ".pytest_cache"}

REGRAS_ESPECIFICAS = [
    ("chave_privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("x_api_key", re.compile(r"(?i)x-api-key[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{12,}")),
    ("token_github", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{22,})")),
    ("chave_anthropic", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
]

# URL com usuário e senha; a senha só conta se não for marcador de modelo (%s, {senha}, ${SENHA}, $SENHA, <senha>).
REGRA_CONNECTION_STRING = re.compile(r"[a-z][a-z0-9+]*://[^\s:/@\"']+:(?P<senha>[^\s@/\"']+)@")
MARCADOR_DE_MODELO = re.compile(r"%s|\{[^}]*\}|\$\{[^}]*\}|\$[A-Za-z_]+|<[^>]*>")

# Atribuição a um nome que sugere segredo, com valor de 8+ caracteres contendo letra e dígito.
# Não vale para arquivos de exemplo (env.example, .env.example), que só trazem nomes e marcadores.
REGRA_ATRIBUICAO = re.compile(
    r"(?i)[a-z_]*(password|passwd|senha|secret|api_key|apikey|token)[a-z_]*[\"']?\s*[:=]\s*[\"']?"
    r"(?P<valor>[^\s\"'<>]{8,})"
)


class Achado(NamedTuple):
    caminho: str
    linha: int
    regra: str


def _arquivo_de_exemplo(caminho: Path) -> bool:
    return caminho.name.endswith(".example")


def _parece_segredo(valor: str) -> bool:
    return bool(re.search(r"[A-Za-z]", valor) and re.search(r"\d", valor))


def _regra_da_linha(linha: str, exemplo: bool) -> str | None:
    for nome, padrao in REGRAS_ESPECIFICAS:
        if padrao.search(linha):
            return nome
    url = REGRA_CONNECTION_STRING.search(linha)
    if url and not MARCADOR_DE_MODELO.fullmatch(url.group("senha")):
        return "connection_string_com_senha"
    if not exemplo:
        casamento = REGRA_ATRIBUICAO.search(linha)
        if casamento and _parece_segredo(casamento.group("valor")):
            return "atribuicao_de_segredo"
    return None


def _arquivos(raiz: Path):
    for caminho in sorted(raiz.rglob("*")):
        if caminho.is_file() and not PASTAS_IGNORADAS.intersection(caminho.relative_to(raiz).parts):
            yield caminho


def varrer(raiz: Path) -> list[Achado]:
    achados = []
    for caminho in _arquivos(raiz):
        conteudo = caminho.read_bytes()
        if b"\x00" in conteudo[:8192]:
            continue
        texto = conteudo.decode("utf-8", errors="replace")
        exemplo = _arquivo_de_exemplo(caminho)
        for numero, linha in enumerate(texto.splitlines(), start=1):
            regra = _regra_da_linha(linha, exemplo)
            if regra:
                achados.append(Achado(caminho.relative_to(raiz).as_posix(), numero, regra))
    return achados


def main(raiz: Path) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    achados = varrer(raiz)
    for achado in achados:
        print(f"{achado.caminho}:{achado.linha}: {achado.regra}")
    if achados:
        print(f"{len(achados)} possível(is) segredo(s). Revise antes de seguir.", file=sys.stderr)
    return 1 if achados else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(Path(sys.argv[1])))
