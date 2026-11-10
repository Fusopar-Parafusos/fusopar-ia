"""Skill fusopar-email: selos, modelo JS e modelo Jinja."""

import importlib.util
import json
import re
import shutil
import struct
import subprocess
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


# --- Modelo JS ---------------------------------------------------------------

RAIZ = SKILLS.parent.parent.parent
CASOS = json.loads((RAIZ / "tests" / "email" / "casos.json").read_text(encoding="utf-8"))
sem_node = pytest.mark.skipif(shutil.which("node") is None, reason="Node não está no PATH")

ALTS = [
    "Great Place To Work: Melhores Empresas Para Trabalhar, Indústria, Brasil 2025",
    "Great Place To Work: Melhores Empresas Para Trabalhar no Rio Grande do Sul, Brasil 2025",
    "Great Place To Work: Melhores Empresas Para Trabalhar na Serra Gaúcha, Brasil 2025",
    "Great Place To Work: Melhores Empresas Para Trabalhar, Varejo, Brasil 2025",
]
VENENO = "A &amp; B &lt;b&gt;&#34;x&#34;&lt;/b&gt; &#39;y&#39;"


def renderizar_js(lista: list[dict]) -> list[dict]:
    r = subprocess.run(
        ["node", str(RAIZ / "tests" / "email" / "renderizar.js")],
        input=json.dumps(lista), capture_output=True, text=True, encoding="utf-8", check=True,
    )
    return json.loads(r.stdout)


_cache: dict[str, dict] = {}


def js(nome: str) -> dict:
    if not _cache:
        nomes = sorted(CASOS)
        _cache.update(zip(nomes, renderizar_js([CASOS[n] for n in nomes])))
    return _cache[nome]


@sem_node
def test_assunto_por_variacao():
    assert js("relatorio")["assunto"] == "[Giro Kanban] 4 itens sem giro há mais de 90 dias — 09/11/2026"
    assert js("aviso")["assunto"] == "[Hub Financeiro] Limite de crédito aprovado — Ferragens Exemplo Ltda"
    assert js("acao")["assunto"] == "[Hub Financeiro] Ação necessária: análise manual — Ferragens Exemplo Ltda"
    assert js("erro")["assunto"] == "[Erro] N8N · Remover STOP — falha ao gravar no D365 (09/11 08:40)"
    assert " — " not in js("minimo")["assunto"]
    assert js("detalhe_multilinha")["assunto"] == "[Erro] Teste — erro com várias linhas"


@sem_node
def test_assunto_nao_escapa():
    assunto = js("escape")["assunto"]
    assert assunto == "[Compras & Estoque] itens \"A\" & 'B'"


@sem_node
def test_escapa_texto_dos_dados():
    html = js("escape")["html"]
    assert html.count(VENENO) >= 7
    assert '<b>"x"</b>' not in html
    assert "Teste &lt;de&gt; escape" in html
    assert 'href="#a&#34;b"' in html
    assert "{{SELOS_URL}}/&#34;x" in html


@sem_node
def test_html_seguro_entra_sem_escape():
    assert '<p id="x">ok</p>' in js("html_seguro")["html"]


@sem_node
@pytest.mark.parametrize("nome,faixa", [("relatorio", "#1DACC9"), ("aviso", "#1DACC9"), ("acao", "#E8A317"), ("erro", "#E5534B")])
def test_cores_por_variacao(nome, faixa):
    html = js(nome)["html"]
    assert f'bgcolor="{faixa}"' in html
    outras = {"#E8A317", "#E5534B"} - {faixa}
    assert not any(f'bgcolor="{c}"' in html for c in outras)
    if nome == "erro":
        assert "#5C1512" in html and "#B3261E" in html and "#F4C7C3" in html
    else:
        assert "#5C1512" not in html


@sem_node
def test_selos_na_ordem_com_alt():
    html = js("relatorio")["html"]
    imgs = re.findall(r"<img [^>]*>", html)
    assert len(imgs) == 4
    for img, nome, alt in zip(imgs, SELOS, ALTS):
        assert f'src="{{{{SELOS_URL}}}}/{nome}"' in img
        assert f'alt="{alt}"' in img
        assert 'width="40"' in img and 'height="40"' in img


@sem_node
def test_sem_selos_sem_img():
    assert "<img" not in js("minimo")["html"]


@sem_node
def test_campos_opcionais_ausentes():
    html = js("minimo")["html"]
    assert "<a " not in html
    assert "Você recebe" not in html
    assert "O que você precisa fazer" not in html
    assert "monospace" not in html
    assert "<table" in html


@sem_node
def test_tarefa_so_no_pedido_de_acao():
    html = js("acao")["html"]
    assert "O que você precisa fazer" in html and "#FFF6E0" in html and "#F0D08A" in html
    assert "Até 11/11/2026" in html


@sem_node
def test_secao_sem_linhas_some():
    html = js("secao_vazia")["html"]
    assert "Cheia" in html and "X1" in html
    assert "Vazia" not in html.replace("Seção vazia", "")


@sem_node
def test_detalhe_quebra_linha():
    html = js("detalhe_multilinha")["html"]
    assert "linha 1<br>linha &lt;2&gt;" in html
    assert "monospace" in html


@sem_node
def test_celula_longa_quebra():
    # Tabela do relatório quebra só entre palavras: com word-break:break-word, no celular
    # "02/07/2026" saiu como "02/07/20" + "26" (print do Outlook Android, 09/11/2026).
    # A ficha (2 colunas, rótulo com largura fixa) aceita quebrar caminho e texto técnico no meio.
    html = js("celula_longa")["html"]
    relatorio = re.search(r"<td[^>]*>\s*24031480", html).group(0)
    ficha = re.search(r"<td[^>]*>\s*/RH/", html).group(0)
    assert "overflow-wrap:break-word" in relatorio and "word-break" not in relatorio
    assert "word-break:break-word" in ficha
    assert "word-break" not in "".join(re.findall(r'<td[^>]*border-top[^>]*font-size:14px;[^>]*>', js("relatorio")["html"]))


@sem_node
@pytest.mark.parametrize("nome,cor", [("relatorio", "#205EA0"), ("erro", "#B3261E")])
def test_botao_tem_fundo_na_celula(nome, cor):
    # O Outlook tirou o estilo do <a> no teste de 09/11/2026 (botão virou texto solto).
    # Fundo no <td> com bgcolor sobrevive a isso e ao Outlook clássico.
    html = js(nome)["html"]
    botao = re.search(r'<td bgcolor="([^"]+)"[^>]*>\s*<a href="[^"]*" style="([^"]*)">', html)
    assert botao and botao.group(1) == cor
    assert "background-color" not in botao.group(2) and "color:#FFFFFF" in botao.group(2)
    # O Outlook clássico ignora padding no <a>: o respiro do botão fica no <td>.
    assert "padding:12px 20px" in botao.group(0).split("<a ")[0]
    assert "padding" not in botao.group(2)


@sem_node
@pytest.mark.parametrize("nome", ["relatorio", "minimo"])
def test_largura_640_no_outlook_classico(nome):
    # O Outlook clássico (motor do Word) ignora max-width: uma tabela de 640px só para ele,
    # em comentário condicional, segura o cartão. Os outros clientes não enxergam.
    html = js(nome)["html"]
    abre = '<!--[if mso]><table role="presentation" width="640" align="center" cellspacing="0" cellpadding="0" border="0"><tr><td><![endif]-->'
    fecha = "<!--[if mso]></td></tr></table><![endif]-->"
    assert html.count(abre) == 1 and html.count(fecha) == 1
    assert html.index(abre) < html.index("max-width:640px") < html.index(fecha)


@sem_node
@pytest.mark.parametrize("nome", sorted(CASOS))
def test_regras_outlook(nome):
    html = js(nome)["html"]
    for proibido in ("<style", "var(--", "<svg", "display:flex", "display:grid"):
        assert proibido not in html
    assert "max-width:640px" in html
    assert "'Segoe UI', Arial, Helvetica, sans-serif" in html
    assert min(int(t) for t in re.findall(r"font-size:(\d+)px", html)) >= 12


# --- Modelo Jinja: mesma saída do JS ------------------------------------------


def normalizar(html: str) -> str:
    return re.sub(r">\s+", ">", re.sub(r"\s+<", "<", re.sub(r"\s+", " ", html))).strip()


_spec = importlib.util.spec_from_file_location("gerar_exemplos_email", RAIZ / "scripts" / "gerar_exemplos_email.py")
gerador = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gerador)
renderizar_jinja = gerador.renderizar_jinja


@sem_node
@pytest.mark.parametrize("nome", sorted(CASOS))
def test_jinja_igual_ao_js(nome):
    jj = renderizar_jinja(CASOS[nome])
    assert jj["assunto"] == js(nome)["assunto"]
    assert normalizar(jj["html"]) == normalizar(js(nome)["html"])


# --- Exemplos estáticos da skill ----------------------------------------------


@pytest.mark.parametrize("nome", ["relatorio", "aviso", "acao", "erro"])
def test_exemplos_estao_atualizados(nome):
    esperado = gerador.gerar(CASOS)[nome]
    arquivo = ASSETS / "exemplos" / f"{nome}.html"
    assert arquivo.exists() and arquivo.read_text(encoding="utf-8") == esperado, (
        "Exemplo desatualizado: rode python scripts/gerar_exemplos_email.py"
    )


@sem_node
def test_selos_quebram_para_baixo_em_tela_estreita():
    # Título e selos em duas tabelas "flutuantes": lado a lado no desktop, selos embaixo no celular.
    html = js("relatorio")["html"]
    titulo = re.search(r'<table [^>]*align="left"[^>]*>', html)
    selos = re.search(r'<table [^>]*align="right"[^>]*>', html)
    assert titulo and 'width="380"' in titulo.group(0) and "max-width:380px" in titulo.group(0)
    assert selos and titulo.start() < selos.start() < html.index("<img")
    assert 'align="right"' not in js("minimo")["html"]


# --- Rodada da revisão final --------------------------------------------------


def test_jinja_escapa_mesmo_sem_autoescape_no_environment():
    # Flask e select_autoescape() não ligam o autoescape para ".html.j2".
    from jinja2 import Environment, FileSystemLoader

    modulo = Environment(loader=FileSystemLoader(ASSETS)).get_template("email_fusopar.html.j2").module
    assert str(modulo.email(CASOS["escape"])) == renderizar_jinja(CASOS["escape"])["html"]
    assert '<b>"x"</b>' not in str(modulo.email(CASOS["escape"]))


@sem_node
def test_numeros_e_nulos_do_n8n():
    html = js("numeros")["html"]
    assert "undefined" not in html and "None" not in html and "null" not in html
    for trecho in (">42<", ">0<", ">37<", ">500<", "Itens: 3 (", "<strong>0</strong>", ">1.5<"):
        assert trecho in normalizar(html), trecho
    assert "sem coluna" in html
    assert "Sem linhas" not in html


@sem_node
def test_assunto_sem_quebra_de_linha():
    assert js("assunto_multilinha")["assunto"] == "[Teste] linha1 linha2 — a b"


@sem_node
def test_selos_url_sem_barra_final():
    assert 'src="https://exemplo.invalid/email/selos/gptw-varejo-2025.png"' in js("selos_sem_barra")["html"]


# --- Fundo do cabeçalho em imagem ---------------------------------------------
# O Outlook novo mostrou o linear-gradient em umas rodadas e não em outras com o mesmo HTML
# (testes de 09/11/2026); imagem de fundo ele não recolore nem descarta. Fica na pasta dos selos.


@pytest.mark.parametrize("nome", ["fundo-cabecalho.png", "fundo-cabecalho-erro.png"])
def test_fundo_png_640(nome):
    dados = (ASSETS / "selos" / nome).read_bytes()
    assert dados[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">I", dados[16:20])[0] == 640
    assert len(dados) < 5_000


def cabecalho(html: str) -> str:
    return re.search(r"<td bgcolor=\"#(?:202951|5C1512)\"[^>]*>", html).group(0)


@sem_node
@pytest.mark.parametrize(
    "nome,arquivo",
    [
        ("selos_sem_barra", "https://exemplo.invalid/email/selos/fundo-cabecalho.png"),
        ("erro", "{{SELOS_URL}}/fundo-cabecalho-erro.png"),
    ],
)
def test_cabecalho_com_fundo_em_imagem(nome, arquivo):
    td = cabecalho(js(nome)["html"])
    assert f'background="{arquivo}"' in td
    assert f"background-image:url({arquivo});" in td
    assert "background-size:100% 100%;" in td
    assert "linear-gradient" not in td


@sem_node
def test_cabecalho_sem_selos_url_fica_com_degrade_css():
    td = cabecalho(js("minimo")["html"])
    assert "linear-gradient" in td and "fundo-cabecalho" not in td
