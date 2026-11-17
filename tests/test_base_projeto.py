"""Skill fusopar-base-projeto: os 13 pilares têm os campos que o modo conferir usa."""

import re
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parent.parent / "plugins" / "fusopar" / "skills" / "fusopar-base-projeto"
PILARES = SKILL / "references" / "pilares.md"
TITULO = re.compile(r"^## (\d+)\. ", re.MULTILINE)


def _blocos() -> dict[int, str]:
    texto = PILARES.read_text(encoding="utf-8")
    partes = TITULO.split(texto)
    # partes = [antes, n1, corpo1, n2, corpo2, ...]
    return {int(partes[i]): partes[i + 1] for i in range(1, len(partes), 2)}


def numeros_dos_titulos() -> list[int]:
    return [int(n) for n in TITULO.findall(PILARES.read_text(encoding="utf-8"))]


def pilares_sem(campo: str) -> list[int]:
    return [n for n, corpo in _blocos().items() if campo not in corpo]


def ordem_de_risco() -> list[int]:
    linha = re.search(r"^Ordem: (.+)$", PILARES.read_text(encoding="utf-8"), re.MULTILINE)
    assert linha, "falta a linha 'Ordem:' em pilares.md"
    return [int(n) for n in linha.group(1).split(",")]


def test_treze_pilares_numerados_em_ordem():
    assert numeros_dos_titulos() == list(range(1, 14))


@pytest.mark.parametrize(
    "campo", ["**Aplica quando:**", "**Por quê:**", "**Como provar:**", "**Exemplo da casa:**", "**Quando:**"]
)
def test_todo_pilar_tem_o_campo(campo: str):
    assert pilares_sem(campo) == []


def test_ordem_de_risco_cobre_cada_pilar_uma_vez():
    assert sorted(ordem_de_risco()) == list(range(1, 14))
    assert ordem_de_risco()[:3] == [3, 6, 2]


def test_skill_md_cabe_no_limite():
    assert len((SKILL / "SKILL.md").read_text(encoding="utf-8").splitlines()) <= 130


def test_skill_md_cita_as_tres_referencias():
    texto = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert all(r in texto for r in ("references/pilares.md", "references/fluxo.md", "references/claude-md.md"))


def test_pilar_2_nao_nega_o_env_example():
    # deny vence allow no Claude Code: um padrão .env.* também bloquearia o .env.example.
    assert "**/.env.*" not in _blocos()[2]


def test_pilar_2_nao_afirma_que_nenhum_repositorio_versiona_o_settings():
    assert "Nenhum dos 31 repositórios" not in _blocos()[2]


def test_pilar_11_aceita_o_executor_da_deploy_setup():
    # O executor da fusopar-deploy-setup fica fora do repositório; o conferir não pode dar FALTA por isso.
    bloco = _blocos()[11]
    assert "fora do repositório" in bloco
    assert "fusopar-deploy-setup" in bloco


def test_fluxo_diz_que_o_dev_automatico_ainda_nao_tem_skill():
    texto = (SKILL / "references" / "fluxo.md").read_text(encoding="utf-8")
    assert "nenhuma skill entrega" in texto
