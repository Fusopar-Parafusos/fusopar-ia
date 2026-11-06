"""Estrutura do marketplace e do plugin fusopar."""

import json
import re
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parent.parent
MARKETPLACE = RAIZ / ".claude-plugin" / "marketplace.json"
PLUGIN = RAIZ / "plugins" / "fusopar"
PLUGIN_JSON = PLUGIN / ".claude-plugin" / "plugin.json"
CHANGELOG = PLUGIN / "CHANGELOG.md"
PASTAS_DE_SKILL = sorted(p for p in (PLUGIN / "skills").iterdir() if p.is_dir())


def _json(caminho: Path) -> dict:
    return json.loads(caminho.read_text(encoding="utf-8"))


def test_marketplace_aponta_para_o_plugin():
    marketplace = _json(MARKETPLACE)
    assert marketplace["name"] == "fusopar"
    plugins = {p["name"]: p for p in marketplace["plugins"]}
    assert "fusopar" in plugins
    assert (RAIZ / plugins["fusopar"]["source"]).resolve() == PLUGIN.resolve()


def test_plugin_json():
    plugin = _json(PLUGIN_JSON)
    assert plugin["name"] == "fusopar"
    assert re.fullmatch(r"\d+\.\d+\.\d+", plugin["version"])
    assert plugin["description"].strip()


def test_versao_no_changelog():
    versao = _json(PLUGIN_JSON)["version"]
    assert re.search(rf"^## {re.escape(versao)}\b", CHANGELOG.read_text(encoding="utf-8"), re.MULTILINE)


@pytest.mark.parametrize("pasta", PASTAS_DE_SKILL, ids=lambda p: p.name)
def test_skill_md_com_nome_igual_a_pasta(pasta: Path):
    texto = (pasta / "SKILL.md").read_text(encoding="utf-8")
    partes = texto.split("---", 2)
    assert texto.startswith("---") and len(partes) == 3, f"{pasta.name}: SKILL.md sem frontmatter"
    frontmatter = yaml.safe_load(partes[1])
    assert frontmatter["name"] == pasta.name
    assert str(frontmatter.get("description", "")).strip()
