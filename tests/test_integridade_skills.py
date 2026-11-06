"""As skills migradas de P:\\TI\\IA\\skills continuam idênticas à origem."""

import hashlib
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
    return {
        p.relative_to(SKILLS).as_posix()
        for p in SKILLS.rglob("*")
        if p.is_file() and p != MANIFESTO
    }


def test_todo_arquivo_do_manifesto_existe_com_o_mesmo_hash():
    divergentes = [
        caminho
        for caminho, esperado in _manifesto().items()
        if not (SKILLS / caminho).is_file()
        or hashlib.sha256((SKILLS / caminho).read_bytes()).hexdigest() != esperado
    ]
    assert divergentes == [], f"arquivos ausentes ou alterados desde a migração: {divergentes}"


def test_nao_ha_arquivo_fora_do_manifesto():
    sobrando = sorted(_arquivos_no_repositorio() - set(_manifesto()))
    assert sobrando == [], f"arquivos que não vieram de P:\\TI\\IA\\skills: {sobrando}"


def test_sem_arquivo_gerado():
    gerados = sorted(a for a in _arquivos_no_repositorio() if "__pycache__" in a or a.endswith(".pyc"))
    assert gerados == []


def test_oito_skills():
    pastas = {p.name for p in SKILLS.iterdir() if p.is_dir()}
    assert pastas == SKILLS_MIGRADAS
