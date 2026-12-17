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
SKILLS_NOVAS = {"fusopar-base-projeto", "fusopar-d365", "fusopar-email", "fusopar-mapa-projetos", "fusopar-megafone", "fusopar-novo-projeto", "fusopar-seguranca-web", "fusopar-xpp"}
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
    arquivos = sorted(a for padrao in ("*.md", "*.html", "*.j2", "*.js") for a in pasta.rglob(padrao))
    for arquivo in arquivos:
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


def test_detector_acusa_endereco_em_js_e_html(tmp_path: Path):
    (tmp_path / "SKILL.md").write_text("ok\n", encoding="utf-8")
    (tmp_path / "a.js").write_text("const u = 'https://interno" + ".fusopar.local/x';\n", encoding="utf-8")
    (tmp_path / "b.html").write_text("<a>fulano" + "@fusopar.com.br</a>\n", encoding="utf-8")
    (tmp_path / "c.j2").write_text("10.0.0" + ".5\n", encoding="utf-8")
    assert len(_problemas_em(tmp_path)) == 3


def _problemas_em(pasta: Path) -> list[str]:
    global SKILLS
    original, SKILLS = SKILLS, pasta.parent
    try:
        return _problemas(pasta)
    finally:
        SKILLS = original


CITACAO_DE_SKILL = re.compile(r"\b(fusopar-[a-z0-9]+(?:-[a-z0-9]+)*|preparing-git-repositories)\b")


def _skills_citadas_inexistentes(skill_md: Path, pastas: set[str]) -> list[str]:
    citadas = set(CITACAO_DE_SKILL.findall(skill_md.read_text(encoding="utf-8")))
    return sorted(citadas - pastas - {"fusopar-ia"})


# Nomes de repositório/pasta que começam com "fusopar-" e não são skill.
NOMES_DE_PROJETO = {
    "fusopar-ia",
    "fusopar-mcp",
    "fusopar-api",
    "fusopar-bi",
    "fusopar-painel-varejo",
    "fusopar-react-projeto",
    "fusopar-parafusos",  # org do GitHub, citada no hook
    "fusopar-deploy",  # script de deploy do Demandas-Compras
}
HOOK = SKILLS.parent / "hooks" / "contexto_fusopar.sh"
TEXTOS_QUE_CITAM_SKILLS = sorted(
    [arquivo for nome in SKILLS_NOVAS for arquivo in (SKILLS / nome).rglob("*.md")] + [HOOK]
)


def test_as_tres_skills_novas_estao_presentes():
    assert SKILLS_NOVAS <= {p.name for p in SKILLS.iterdir() if p.is_dir()}


@pytest.mark.parametrize("arquivo", TEXTOS_QUE_CITAM_SKILLS, ids=lambda p: p.relative_to(SKILLS.parent).as_posix())
def test_skills_citadas_existem(arquivo: Path):
    pastas = {p.name for p in SKILLS.iterdir() if p.is_dir()}
    assert _skills_citadas_inexistentes(arquivo, pastas | NOMES_DE_PROJETO) == []


def test_detector_acusa_skill_inexistente(tmp_path: Path):
    skill_md = tmp_path / "SKILL.md"
    skill_md.write_text("Use fusopar-login e depois fusopar-inexistente.\n", encoding="utf-8")
    assert _skills_citadas_inexistentes(skill_md, {"fusopar-login"}) == ["fusopar-inexistente"]
