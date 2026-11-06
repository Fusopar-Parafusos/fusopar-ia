"""Varredura de segredo: acusa valor real, ignora nome de variável sem valor, nunca mostra o valor."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "varrer_segredos.py"
_spec = importlib.util.spec_from_file_location("varrer_segredos", _SCRIPT)
varredura = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(varredura)

# Montados por concatenação para este arquivo não ser acusado pela própria varredura.
_VALOR_DA_CHAVE = "3f9a8c7d" + "6e5b4a39"
_API_KEY = "x-api-key" + ": " + _VALOR_DA_CHAVE
_SENHA = "password" + "=Abc12345"

ACUSA = [
    "-----BEGIN RSA " + "PRIVATE KEY-----",
    _API_KEY,
    "DATABASE_URL=postgresql://user:" + "Senha123@host/db",
    'client_secret = "abcd' + '1234efgh"',
    _SENHA,
    "token: ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8",
    "ANTHROPIC_API_KEY=sk-ant-" + "api03-abcdefghij0123456789",
]

NAO_ACUSA = [
    ("env.example", "CLIENT_SECRET="),
    ("env.example", "PASSWORD=<preencher>"),
    ("env.example", "AUTH_SECRET=troque-isto"),
    ("README.md", "nunca grave senha no código"),
    ("audit.py", 'GH_URL_TEMPLATE = "https://%s:%s@github.com/%s.git"'),
    ("config.py", 'URL = f"postgresql://{usuario}:{senha}@{host}/db"'),
    ("deploy.sh", 'git clone "https://${GH_USER}:${GH_TOKEN}@github.com/x.git"'),
]


def test_acusa_valor_real_em_env_example(tmp_path: Path):
    (tmp_path / "env.example").write_text("CLIENT_SECRET=" + "Xy7~abc.Def8Qw\n", encoding="utf-8")
    assert [(a.caminho, a.linha) for a in varredura.varrer(tmp_path)] == [("env.example", 1)]


@pytest.mark.parametrize("linha", ACUSA)
def test_acusa_segredo(tmp_path: Path, linha: str):
    (tmp_path / "config.txt").write_text(f"primeira\n{linha}\n", encoding="utf-8")
    achados = varredura.varrer(tmp_path)
    assert [(a.caminho, a.linha) for a in achados] == [("config.txt", 2)]


@pytest.mark.parametrize(("arquivo", "linha"), NAO_ACUSA)
def test_nao_acusa_nome_sem_valor(tmp_path: Path, arquivo: str, linha: str):
    (tmp_path / arquivo).write_text(linha + "\n", encoding="utf-8")
    assert varredura.varrer(tmp_path) == []


def test_ignora_binario_e_pasta_git(tmp_path: Path):
    (tmp_path / "fonte.woff2").write_bytes(b"\x00" + _SENHA.encode() + b"\x00")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text(_SENHA + "\n", encoding="utf-8")
    assert varredura.varrer(tmp_path) == []


def test_cli_sai_1_e_nao_mostra_o_valor(tmp_path: Path):
    (tmp_path / "config.txt").write_text(_API_KEY + "\n", encoding="utf-8")
    resultado = subprocess.run(
        [sys.executable, str(_SCRIPT), str(tmp_path)], capture_output=True, text=True, encoding="utf-8"
    )
    assert resultado.returncode == 1
    assert "config.txt:1" in resultado.stdout
    assert _VALOR_DA_CHAVE not in resultado.stdout + resultado.stderr


def test_cli_sai_0_sem_achado(tmp_path: Path):
    (tmp_path / "README.md").write_text("tudo limpo\n", encoding="utf-8")
    resultado = subprocess.run([sys.executable, str(_SCRIPT), str(tmp_path)], capture_output=True, text=True)
    assert resultado.returncode == 0
