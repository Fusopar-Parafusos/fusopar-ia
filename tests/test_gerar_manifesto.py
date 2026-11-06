"""O gerador de manifesto serve também para regenerar dentro da própria pasta de skills."""

import importlib.util
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "gerar_manifesto_origem.py"
_spec = importlib.util.spec_from_file_location("gerar_manifesto_origem", _SCRIPT)
gerador = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gerador)


def test_manifesto_dentro_da_origem_nao_lista_a_si_mesmo(tmp_path: Path):
    (tmp_path / "skill-a").mkdir()
    (tmp_path / "skill-a" / "SKILL.md").write_text("conteúdo", encoding="utf-8")
    (tmp_path / "skill-a" / "__pycache__").mkdir()
    (tmp_path / "skill-a" / "__pycache__" / "x.pyc").write_bytes(b"\x00")
    saida = tmp_path / "ORIGEM.sha256"
    saida.write_text("manifesto antigo\n", encoding="utf-8")

    gerador.main(tmp_path, saida)

    caminhos = [linha.split("  ", 1)[1] for linha in saida.read_text(encoding="utf-8").splitlines()]
    assert caminhos == ["skill-a/SKILL.md"]


def test_regenerar_no_lugar_fica_nas_pastas_do_manifesto_antigo(tmp_path: Path):
    for pasta in ("migrada", "nova"):
        (tmp_path / pasta).mkdir()
        (tmp_path / pasta / "SKILL.md").write_text(pasta, encoding="utf-8")
    saida = tmp_path / "ORIGEM.sha256"
    saida.write_text("abc  migrada/SKILL.md\n", encoding="utf-8")

    gerador.main(tmp_path, saida)

    caminhos = [linha.split("  ", 1)[1] for linha in saida.read_text(encoding="utf-8").splitlines()]
    assert caminhos == ["migrada/SKILL.md"]
