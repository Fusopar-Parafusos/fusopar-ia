"""Skills escritas no repositório (não migradas): sem endereço interno e só as previstas."""

import re
from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parent.parent / "plugins" / "fusopar" / "skills"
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
SKILLS_NOVAS = {"fusopar-d365", "fusopar-mapa-projetos", "fusopar-novo-projeto"}
NOVAS_PRESENTES = sorted(p for p in SKILLS.iterdir() if p.is_dir() and p.name in SKILLS_NOVAS)

HOSTS_PERMITIDOS = {"github.com", "learn.microsoft.com"}
PROIBIDOS = [
    ("IPv4", re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")),
    ("host do D365", re.compile(r"dynamics\.com", re.IGNORECASE)),
    ("GUID", re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.IGNORECASE)),
    ("e-mail", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")),
]
URL = re.compile(r"https?://([^/\s)`\"'>]+)")


def test_pastas_do_plugin_sao_migradas_mais_novas():
    pastas = {p.name for p in SKILLS.iterdir() if p.is_dir()}
    assert pastas - SKILLS_MIGRADAS - SKILLS_NOVAS == set()


def _problemas(pasta: Path) -> list[str]:
    problemas = []
    for arquivo in sorted(pasta.rglob("*.md")):
        for numero, linha in enumerate(arquivo.read_text(encoding="utf-8").splitlines(), start=1):
            onde = f"{arquivo.relative_to(SKILLS).as_posix()}:{numero}"
            problemas += [f"{onde}: {nome}" for nome, padrao in PROIBIDOS if padrao.search(linha)]
            problemas += [f"{onde}: URL de {host}" for host in URL.findall(linha) if host not in HOSTS_PERMITIDOS]
    return problemas


@pytest.mark.parametrize("pasta", NOVAS_PRESENTES, ids=lambda p: p.name)
def test_skill_nova_sem_endereco_interno(pasta: Path):
    assert _problemas(pasta) == []


def test_detector_acusa_endereco_interno(tmp_path: Path):
    (tmp_path / "SKILL.md").write_text(
        "banco em 10.0.0" + ".5\nvia https://interno" + ".fusopar.local/x\ncontato fulano" + "@fusopar.com.br\n",
        encoding="utf-8",
    )
    assert len(_problemas_em(tmp_path)) == 3


def _problemas_em(pasta: Path) -> list[str]:
    global SKILLS
    original, SKILLS = SKILLS, pasta.parent
    try:
        return _problemas(pasta)
    finally:
        SKILLS = original
