"""Hook de início de sessão: lembrete curto só em repositório suportefusopar/."""

import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
SCRIPT = RAIZ / "plugins" / "fusopar" / "hooks" / "contexto_fusopar.sh"
HOOKS_JSON = RAIZ / "plugins" / "fusopar" / "hooks" / "hooks.json"


def _git(pasta: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=pasta, check=True, capture_output=True)


def _repo(pasta: Path, origin: str | None = None, claude_md: bool = True) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    _git(pasta, "init", "-q")
    if origin:
        _git(pasta, "remote", "add", "origin", origin)
    if claude_md:
        (pasta / "CLAUDE.md").write_text("# projeto\n", encoding="utf-8")
    return pasta


def _rodar(pasta: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", SCRIPT.as_posix()], cwd=pasta, capture_output=True, text=True, encoding="utf-8", timeout=20
    )


def test_fora_de_git_nao_imprime_nada(tmp_path: Path):
    resultado = _rodar(tmp_path)
    assert (resultado.returncode, resultado.stdout, resultado.stderr) == (0, "", "")


def test_sem_origin_nao_imprime_nada(tmp_path: Path):
    resultado = _rodar(_repo(tmp_path / "r"))
    assert (resultado.returncode, resultado.stdout, resultado.stderr) == (0, "", "")


def test_outro_dono_nao_imprime_nada(tmp_path: Path):
    resultado = _rodar(_repo(tmp_path / "r", "https://github.com/outra-org/x.git"))
    assert (resultado.returncode, resultado.stdout) == (0, "")


@pytest.mark.parametrize(
    "origin",
    [
        "https://github.com/suportefusopar/x.git",
        "git@github.com:suportefusopar/x.git",
        "git@github-fusopar:suportefusopar/x.git",
        "https://github.com/suportefusopar/x",
        "https://github.com/suportefusopar/x/",
        "https://github.com/SuporteFusopar/x.git",
    ],
)
def test_projeto_fusopar_imprime_lembrete(tmp_path: Path, origin: str):
    resultado = _rodar(_repo(tmp_path / "r", origin))
    assert resultado.returncode == 0
    assert "Projeto Fusopar (suportefusopar/x)" in resultado.stdout
    assert "CLAUDE.md deste projeto vence" in resultado.stdout
    assert "fusopar-d365" in resultado.stdout
    assert "fusopar-mapa-projetos" in resultado.stdout
    assert len(resultado.stdout.strip().splitlines()) <= 15


def test_sem_claude_md_sugere_novo_projeto(tmp_path: Path):
    resultado = _rodar(_repo(tmp_path / "r", "https://github.com/suportefusopar/x.git", claude_md=False))
    linhas = [linha for linha in resultado.stdout.splitlines() if "fusopar-novo-projeto" in linha]
    assert len(linhas) == 1
    assert "ofereça" in linhas[0]


def test_com_claude_md_nao_sugere(tmp_path: Path):
    resultado = _rodar(_repo(tmp_path / "r", "https://github.com/suportefusopar/x.git"))
    assert "fusopar-novo-projeto" not in resultado.stdout


def test_caminho_com_espaco(tmp_path: Path):
    resultado = _rodar(_repo(tmp_path / "Automacao Python", "https://github.com/suportefusopar/x.git"))
    assert "Projeto Fusopar (suportefusopar/x)" in resultado.stdout


def test_hooks_json_registra_o_script_no_session_start():
    import json

    hooks = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    comandos = [h["command"] for grupo in hooks for h in grupo["hooks"]]
    assert comandos == ['bash "${CLAUDE_PLUGIN_ROOT}/hooks/contexto_fusopar.sh"']


@pytest.mark.parametrize(
    "origin",
    [
        "https://github.com/notsuportefusopar/x.git",
        "https://github.com/suportefusopar-outro/x.git",
        "https://github.com/suportefusopar/x/y.git",
        "https://github.com/notFusopar-Parafusos/x.git",
        "https://github.com/Fusopar-Parafusos-x/x.git",
        "https://github.com/Fusopar-Parafusos/x/y.git",
    ],
)
def test_dono_parecido_nao_imprime_nada(tmp_path: Path, origin: str):
    resultado = _rodar(_repo(tmp_path / "r", origin))
    assert (resultado.returncode, resultado.stdout, resultado.stderr) == (0, "", "")


def test_claude_md_dentro_de_ponto_claude_conta(tmp_path: Path):
    pasta = _repo(tmp_path / "r", "https://github.com/suportefusopar/x.git", claude_md=False)
    (pasta / ".claude").mkdir()
    (pasta / ".claude" / "CLAUDE.md").write_text("# projeto\n", encoding="utf-8")
    assert "fusopar-novo-projeto" not in _rodar(pasta).stdout


@pytest.mark.parametrize(
    "origin",
    [
        "https://github.com/Fusopar-Parafusos/x.git",
        "git@github.com:Fusopar-Parafusos/x.git",
        "git@github-fusopar:Fusopar-Parafusos/x.git",
        "https://github.com/Fusopar-Parafusos/x",
        "https://github.com/Fusopar-Parafusos/x/",
        "https://github.com/fusopar-parafusos/x.git",
    ],
)
def test_org_fusopar_parafusos_imprime_lembrete(tmp_path: Path, origin: str):
    resultado = _rodar(_repo(tmp_path / "r", origin))
    assert resultado.returncode == 0
    assert "CLAUDE.md deste projeto vence" in resultado.stdout
    assert "Projeto Fusopar (" in resultado.stdout
    assert "/x)" in resultado.stdout


def test_dono_real_aparece_no_lembrete(tmp_path: Path):
    resultado = _rodar(_repo(tmp_path / "r", "https://github.com/Fusopar-Parafusos/x.git"))
    assert "Projeto Fusopar (Fusopar-Parafusos/x)" in resultado.stdout


def test_com_claude_md_oferece_conferir(tmp_path: Path):
    resultado = _rodar(_repo(tmp_path / "r", "https://github.com/suportefusopar/x.git"))
    linhas = [linha for linha in resultado.stdout.splitlines() if "fusopar-base-projeto" in linha]
    assert len(linhas) == 1
    assert "conferir" in linhas[0]
    assert "fusopar-novo-projeto" not in resultado.stdout


def test_sem_claude_md_nao_oferece_conferir(tmp_path: Path):
    resultado = _rodar(_repo(tmp_path / "r", "https://github.com/suportefusopar/x.git", claude_md=False))
    assert "fusopar-base-projeto" not in resultado.stdout
