"""Renderiza o modelo Jinja da skill fusopar-email."""

import json
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from markupsafe import escape

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "plugins" / "fusopar" / "skills" / "fusopar-email" / "assets"

_modelo = Environment(loader=FileSystemLoader(ASSETS), autoescape=True).get_template("email_fusopar.html.j2")


def renderizar_jinja(d: dict) -> dict:
    """Mesmo contrato do montarEmail do JS: devolve {"assunto", "html"}."""
    return {"assunto": str(_modelo.module.assunto(d)).strip(), "html": str(_modelo.module.email(d))}


EXEMPLOS = ("relatorio", "aviso", "acao", "erro")


def gerar(casos: dict) -> dict[str, str]:
    """Documento HTML completo de cada exemplo (nome → html), a partir de tests/email/casos.json."""
    documentos = {}
    for nome in EXEMPLOS:
        r = renderizar_jinja(casos[nome])
        documentos[nome] = (
            "<!DOCTYPE html>\n"
            '<html lang="pt-BR">\n<head>\n<meta charset="UTF-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
            '<meta name="color-scheme" content="light">\n<meta name="supported-color-schemes" content="light">\n'
            f"<title>{escape(r['assunto'])}</title>\n</head>\n"
            '<body style="margin:0;padding:0;background-color:#F1F3F7;">\n'
            f"{r['html']}\n</body>\n</html>\n"
        )
    return documentos


if __name__ == "__main__":
    casos = json.loads((RAIZ / "tests" / "email" / "casos.json").read_text(encoding="utf-8"))
    destino = ASSETS / "exemplos"
    destino.mkdir(exist_ok=True)
    for nome, html in gerar(casos).items():
        (destino / f"{nome}.html").write_text(html, encoding="utf-8", newline="\n")
        print(f"gerado: exemplos/{nome}.html")
