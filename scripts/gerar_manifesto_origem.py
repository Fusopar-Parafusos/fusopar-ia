"""Grava o SHA-256 de cada arquivo de uma pasta de skills (só lê a origem).

Uso: python scripts/gerar_manifesto_origem.py <pasta_origem> <arquivo_saida>
"""

import hashlib
import sys
from pathlib import Path


def _ignorado(caminho: Path) -> bool:
    return "__pycache__" in caminho.parts or caminho.suffix == ".pyc"


def _pastas_do_manifesto_antigo(origem: Path, saida: Path) -> set[str] | None:
    """Regenerando dentro da própria origem, o manifesto continua cobrindo só as pastas que já cobria
    (as skills migradas); skills escritas no repositório não entram."""
    if not saida.is_file() or saida.resolve().parent != origem.resolve():
        return None
    linhas = [linha.split("  ", 1)[1] for linha in saida.read_text(encoding="utf-8").splitlines() if "  " in linha]
    return {linha.split("/", 1)[0] for linha in linhas} or None


def main(origem: Path, saida: Path) -> int:
    pastas = _pastas_do_manifesto_antigo(origem, saida)
    linhas = sorted(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(origem).as_posix()}"
        for p in origem.rglob("*")
        if p.is_file()
        and not _ignorado(p.relative_to(origem))
        and p.resolve() != saida.resolve()
        and (pastas is None or p.relative_to(origem).parts[0] in pastas)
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
