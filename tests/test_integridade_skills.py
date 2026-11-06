"""As skills migradas de P:\\TI\\IA\\skills continuam idênticas à origem."""

import hashlib
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SKILLS = RAIZ / "plugins" / "fusopar" / "skills"
MANIFESTO = SKILLS / "ORIGEM.sha256"
SKILLS_MIGRADAS = {
    "fusopar-cadastro-acesso",
    "fusopar-code-review",
    "fusopar-deploy-setup",
    "fusopar-design-system",
    "fusopar-dev-audit",
    "fusopar-dev-migrate",
    "fusopar-login",
    "preparing-git-repositories",
}


def _manifesto() -> dict[str, str]:
    linhas = MANIFESTO.read_text(encoding="utf-8").splitlines()
    return {caminho: hash_ for hash_, caminho in (linha.split("  ", 1) for linha in linhas if linha)}


def _arquivos_no_repositorio() -> set[str]:
    """Arquivos versionados (o __pycache__ que os testes das skills criam não conta: o git o ignora)."""
    saida = subprocess.run(
        ["git", "ls-files", "-z", "--", str(SKILLS)], cwd=RAIZ, capture_output=True, check=True
    ).stdout.decode("utf-8")
    prefixo = SKILLS.relative_to(RAIZ).as_posix() + "/"
    return {c.removeprefix(prefixo) for c in saida.split("\0") if c} - {MANIFESTO.name}


def test_todo_arquivo_do_manifesto_existe_com_o_mesmo_hash():
    divergentes = [
        caminho
        for caminho, esperado in _manifesto().items()
        if not (SKILLS / caminho).is_file()
        or hashlib.sha256((SKILLS / caminho).read_bytes()).hexdigest() != esperado
    ]
    assert divergentes == [], f"arquivos ausentes ou alterados desde a migração: {divergentes}"


def test_nao_ha_arquivo_fora_do_manifesto_nas_migradas():
    nas_migradas = {a for a in _arquivos_no_repositorio() if a.split("/", 1)[0] in SKILLS_MIGRADAS}
    sobrando = sorted(nas_migradas - set(_manifesto()))
    assert sobrando == [], f"arquivos que não vieram de P:\\TI\\IA\\skills: {sobrando}"


def test_sem_arquivo_gerado():
    gerados = sorted(a for a in _arquivos_no_repositorio() if "__pycache__" in a or a.endswith(".pyc"))
    assert gerados == []


def test_as_oito_migradas_estao_presentes():
    pastas = {p.name for p in SKILLS.iterdir() if p.is_dir()}
    assert SKILLS_MIGRADAS <= pastas
