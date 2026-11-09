"""Renderiza o modelo Jinja da skill fusopar-email."""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "plugins" / "fusopar" / "skills" / "fusopar-email" / "assets"

_modelo = Environment(loader=FileSystemLoader(ASSETS), autoescape=True).get_template("email_fusopar.html.j2")


def renderizar_jinja(d: dict) -> dict:
    """Mesmo contrato do montarEmail do JS: devolve {"assunto", "html"}."""
    return {"assunto": str(_modelo.module.assunto(d)).strip(), "html": str(_modelo.module.email(d))}
