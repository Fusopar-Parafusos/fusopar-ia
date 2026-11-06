"""Grava o SHA-256 de cada arquivo de uma pasta de skills (só lê a origem).

Uso: python scripts/gerar_manifesto_origem.py <pasta_origem> <arquivo_saida>
"""

import hashlib
import sys
from pathlib import Path


def _ignorado(caminho: Path) -> bool:
    return "__pycache__" in caminho.parts or caminho.suffix == ".pyc"


def main(origem: Path, saida: Path) -> int:
    linhas = sorted(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(origem).as_posix()}"
        for p in origem.rglob("*")
        if p.is_file() and not _ignorado(p.relative_to(origem)) and p.resolve() != saida.resolve()
    )
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text("\n".join(linhas) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(linhas)} arquivos em {saida}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2])))
