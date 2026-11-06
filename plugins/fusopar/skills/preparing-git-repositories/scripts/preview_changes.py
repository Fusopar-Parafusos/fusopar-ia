#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gera a previa (diff unificado) das alteracoes propostas, sem tocar no projeto.

Fluxo esperado:
  1. Escreva os arquivos propostos em um diretorio temporario (staging), fora do
     projeto, espelhando os caminhos relativos da raiz.
  2. Rode este script para gerar o diff unificado (criacao, modificacao, remocao).
  3. Mostre o diff ao usuario e espere aprovacao explicita.
  4. Somente depois copie os arquivos aprovados para o projeto.

O script e SOMENTE LEITURA sobre a raiz e sobre o staging.

Uso:
    python preview_changes.py --root RAIZ --staging DIR
                              [--delete CAMINHO ...] [--commands ARQUIVO]
                              [--format markdown|json|both] [--context N]

Remocoes tambem podem ser declaradas em um arquivo `_DELETE.txt` dentro do
staging (um caminho relativo por linha, `#` para comentario).

Codigos de saida:
    0  previa gerada
    2  erro (staging inexistente, raiz invalida, nada legivel)
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

try:  # reaproveita os padroes de segredo da auditoria
    from audit_repository import SECRET_PATTERNS, mask_secret, looks_placeholder
except Exception:  # pragma: no cover - fallback defensivo
    SECRET_PATTERNS = []

    def mask_secret(value):
        value = str(value or "")
        n = len(value)
        if n <= 6:
            return "*" * n + " (%d chars)" % n
        return value[:3] + "***" + " (%d chars)" % n

    def looks_placeholder(value):
        return False

EXIT_OK = 0
EXIT_ERROR = 2

DELETE_MANIFEST = "_DELETE.txt"
MAX_BYTES = 2 * 1024 * 1024


def posix(path: str) -> str:
    return path.replace("\\", "/")


def read_lines(path: str):
    """Devolve (linhas, tipo) onde tipo em {'text','binary','missing','unreadable'}."""
    try:
        with open(path, "rb") as fh:
            raw = fh.read(MAX_BYTES + 1)
    except FileNotFoundError:
        return [], "missing"
    except OSError:
        return [], "unreadable"
    truncated = len(raw) > MAX_BYTES
    raw = raw[:MAX_BYTES]
    if b"\0" in raw[:8192]:
        return [], "binary"
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:  # pragma: no cover
        text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines(keepends=True)
    if truncated:
        lines.append("\n[... conteudo truncado em %d bytes para a previa ...]\n" % MAX_BYTES)
    return lines, "text"


def mask_diff_line(line: str) -> str:
    """Substitui qualquer valor sensivel por mascara antes de exibir o diff."""
    if not SECRET_PATTERNS:
        return line
    masked = line
    for _pid, _sev, _label, rx, group in SECRET_PATTERNS:
        for m in rx.finditer(masked):
            try:
                value = m.group(group) if group else m.group(0)
            except IndexError:
                value = m.group(0)
            if not value or len(value) < 6:
                continue
            if looks_placeholder(value):
                continue
            masked = masked.replace(value, mask_secret(value))
    return masked


def unified(root_rel: str, old_lines, new_lines, context: int):
    diff = difflib.unified_diff(
        old_lines, new_lines,
        fromfile="a/%s" % root_rel, tofile="b/%s" % root_rel,
        n=context, lineterm="\n",
    )
    out = []
    for line in diff:
        if not line.endswith("\n"):
            line += "\n"
        out.append(mask_diff_line(line))
    return "".join(out)


def collect_staging(staging: str):
    files = []
    for dirpath, dirnames, filenames in os.walk(staging, followlinks=False):
        dirnames[:] = [d for d in sorted(dirnames) if d != ".git"]
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = posix(os.path.relpath(full, staging))
            if rel == DELETE_MANIFEST:
                continue
            files.append(rel)
    return files


def read_delete_manifest(staging: str):
    path = os.path.join(staging, DELETE_MANIFEST)
    if not os.path.exists(path):
        return []
    out = []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("#"):
                    out.append(posix(line))
    except OSError:
        return []
    return out


def build_preview(root: str, staging: str, deletes, context: int) -> dict:
    entries = []
    for rel in collect_staging(staging):
        target = os.path.join(root, rel.replace("/", os.sep))
        src = os.path.join(staging, rel.replace("/", os.sep))
        new_lines, new_kind = read_lines(src)
        old_lines, old_kind = read_lines(target)

        if new_kind == "unreadable":
            entries.append({"action": "erro", "path": rel, "diff": "",
                            "note": "arquivo proposto nao pode ser lido no staging"})
            continue
        if old_kind == "missing":
            action = "Criar"
        elif new_kind == "binary" or old_kind == "binary":
            action = "Modificar"
        else:
            action = "Modificar"

        if new_kind == "binary" or old_kind == "binary":
            entries.append({"action": action, "path": rel, "diff": "",
                            "note": "conteudo binario: diff omitido"})
            continue
        if old_kind == "unreadable":
            entries.append({"action": action, "path": rel, "diff": "",
                            "note": "arquivo atual sem permissao de leitura: diff nao gerado"})
            continue

        diff = unified(rel, old_lines, new_lines, context)
        if not diff:
            entries.append({"action": "Sem alteracao", "path": rel, "diff": "",
                            "note": "conteudo identico ao atual"})
        else:
            entries.append({"action": action, "path": rel, "diff": diff, "note": ""})

    for rel in deletes:
        target = os.path.join(root, rel.replace("/", os.sep))
        old_lines, old_kind = read_lines(target)
        if old_kind == "missing":
            entries.append({"action": "Remover", "path": rel, "diff": "",
                            "note": "arquivo nao existe: nada a remover"})
            continue
        if old_kind in ("binary", "unreadable"):
            entries.append({"action": "Remover", "path": rel, "diff": "",
                            "note": "conteudo %s: diff omitido" % old_kind})
            continue
        entries.append({"action": "Remover", "path": rel,
                        "diff": unified(rel, old_lines, [], context), "note": ""})

    return {"root": posix(root), "staging": posix(staging), "entries": entries}


def render_markdown(preview: dict, commands) -> str:
    out = []
    a = out.append
    a("## Alteracoes propostas")
    a("")
    if not preview["entries"]:
        a("Nenhuma alteracao proposta.")
    else:
        a("| Acao | Arquivo | Observacao |")
        a("|---|---|---|")
        for e in preview["entries"]:
            a("| %s | `%s` | %s |" % (e["action"], e["path"], e["note"] or "-"))
    a("")
    a("## Diferencas propostas")
    a("")
    any_diff = False
    for e in preview["entries"]:
        if not e["diff"]:
            continue
        any_diff = True
        a("`%s` (%s):" % (e["path"], e["action"]))
        a("")
        a("```diff")
        a(e["diff"].rstrip("\n"))
        a("```")
        a("")
    if not any_diff:
        a("Nenhum diff textual a exibir.")
        a("")
    a("## Comandos propostos")
    a("")
    if commands:
        a("```bash")
        for cmd in commands:
            a(cmd)
        a("```")
    else:
        a("Nenhum comando proposto nesta etapa.")
    a("")
    a("> Previa gerada sem modificar o projeto. Valores sensiveis aparecem mascarados.")
    a("")
    return "\n".join(out)


def parse_args(argv):
    p = argparse.ArgumentParser(
        description="Gera diff unificado das alteracoes propostas, sem alterar o projeto.")
    p.add_argument("--root", required=True, help="raiz do projeto (nao e modificada)")
    p.add_argument("--staging", required=True,
                   help="diretorio temporario com os arquivos propostos")
    p.add_argument("--delete", action="append", default=[], metavar="CAMINHO",
                   help="caminho relativo a remover (pode repetir)")
    p.add_argument("--commands", help="arquivo texto com os comandos propostos")
    p.add_argument("--format", choices=("markdown", "json", "both"), default="markdown")
    p.add_argument("--context", type=int, default=3)
    return p.parse_args(argv)


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    args = parse_args(argv if argv is not None else sys.argv[1:])
    root = os.path.abspath(os.path.expanduser(args.root))
    staging = os.path.abspath(os.path.expanduser(args.staging))

    if not os.path.isdir(root):
        sys.stderr.write("Previa nao gerada: raiz inexistente ou nao e diretorio: %s\n"
                         % posix(root))
        return EXIT_ERROR
    if not os.path.isdir(staging):
        sys.stderr.write("Previa nao gerada: staging inexistente ou nao e diretorio: %s\n"
                         % posix(staging))
        return EXIT_ERROR
    if os.path.realpath(staging) == os.path.realpath(root) or \
            os.path.realpath(staging).startswith(os.path.realpath(root) + os.sep):
        sys.stderr.write("Previa nao gerada: o staging nao pode estar dentro da raiz "
                         "do projeto (%s)\n" % posix(staging))
        return EXIT_ERROR

    deletes = list(dict.fromkeys([posix(d) for d in args.delete] +
                                 read_delete_manifest(staging)))

    commands = []
    if args.commands:
        try:
            with open(args.commands, "r", encoding="utf-8", errors="replace") as fh:
                commands = [ln.rstrip("\n") for ln in fh if ln.strip()]
        except OSError as exc:
            sys.stderr.write("Previa nao gerada: arquivo de comandos ilegivel (%s)\n" % exc)
            return EXIT_ERROR

    preview = build_preview(root, staging, deletes, max(0, args.context))
    preview["commands"] = commands

    if args.format in ("markdown", "both"):
        sys.stdout.write(render_markdown(preview, commands))
    if args.format == "both":
        sys.stdout.write("\n<!-- JSON -->\n")
    if args.format in ("json", "both"):
        sys.stdout.write(json.dumps(preview, indent=2, ensure_ascii=False) + "\n")
    return EXIT_OK


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(EXIT_ERROR)
    except Exception as exc:  # pragma: no cover
        sys.stderr.write("Previa nao gerada: erro interno %r\n" % (exc,))
        sys.exit(EXIT_ERROR)
