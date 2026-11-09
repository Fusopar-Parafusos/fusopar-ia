"""Skill fusopar-email: selos, modelo JS e modelo Jinja."""

import struct
from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parent.parent / "plugins" / "fusopar" / "skills"
ASSETS = SKILLS / "fusopar-email" / "assets"

SELOS = [
    "gptw-industria-2025.png",
    "gptw-rio-grande-do-sul-2025.png",
    "gptw-serra-gaucha-2025.png",
    "gptw-varejo-2025.png",
]


@pytest.mark.parametrize("nome", SELOS)
def test_selo_png_80(nome):
    dados = (ASSETS / "selos" / nome).read_bytes()
    assert dados[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", dados[16:24]) == (80, 80)
    assert len(dados) < 40_000
