#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes do preview_changes.py.

A previa nunca deve modificar a raiz do projeto nem o staging.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPTS_DIR = os.path.abspath(os.path.join(TESTS_DIR, os.pardir, "scripts"))
PREVIEW = os.path.join(SCRIPTS_DIR, "preview_changes.py")

FAKE_TOKEN = "ghp_" + "Z9y8X7w6V5u4T3s2R1q0P9o8N7m6L5k4J3h2"


def run_preview(*args):
    cmd = [sys.executable, PREVIEW, "--format", "both"] + list(args)
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    md, _, raw = proc.stdout.partition("<!-- JSON -->")
    data = json.loads(raw) if raw.strip() else {}
    return proc.returncode, md, data, proc.stderr


def write(base, rel, content):
    path = os.path.join(base, rel.replace("/", os.sep))
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    mode = "wb" if isinstance(content, bytes) else "w"
    kwargs = {} if isinstance(content, bytes) else {"encoding": "utf-8", "newline": ""}
    with open(path, mode, **kwargs) as fh:
        fh.write(content)
    return path


def snapshot(root):
    result = {}
    for dirpath, _dirs, files in os.walk(root):
        for name in sorted(files):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace("\\", "/")
            with open(full, "rb") as fh:
                result[rel] = hashlib.sha256(fh.read()).hexdigest()
    return result


def entry(data, path):
    for e in data.get("entries", []):
        if e["path"] == path:
            return e
    return None


class PreviewCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="prepgit preview ")
        self.root = os.path.join(self.tmp, "meu projeto")
        self.staging = os.path.join(self.tmp, "staging")
        os.makedirs(self.root)
        os.makedirs(self.staging)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestPreview(PreviewCase):
    def test_new_file_produces_creation_diff(self):
        write(self.root, "README.md", "# App\n")
        write(self.staging, ".gitignore", "node_modules/\n.env\n")

        before_root, before_staging = snapshot(self.root), snapshot(self.staging)
        code, md, data, err = run_preview("--root", self.root, "--staging", self.staging)
        self.assertEqual(code, 0, err)
        self.assertEqual(snapshot(self.root), before_root, "previa alterou o projeto")
        self.assertEqual(snapshot(self.staging), before_staging)

        e = entry(data, ".gitignore")
        self.assertEqual(e["action"], "Criar")
        self.assertIn("+node_modules/", e["diff"])
        self.assertIn("--- a/.gitignore", e["diff"])
        self.assertIn("```diff", md)
        self.assertIn("| Criar | `.gitignore` |", md)

    def test_modified_file_shows_full_diff(self):
        write(self.root, ".gitignore", "node_modules/\n")
        write(self.staging, ".gitignore", "node_modules/\ndist/\n.env\n")
        code, md, data, _ = run_preview("--root", self.root, "--staging", self.staging)
        e = entry(data, ".gitignore")
        self.assertEqual(e["action"], "Modificar")
        self.assertIn("+dist/", e["diff"])
        self.assertIn("+.env", e["diff"])
        self.assertNotIn("-node_modules/", e["diff"], "regra existente foi preservada")

    def test_identical_file_reports_no_change(self):
        write(self.root, "README.md", "# App\n")
        write(self.staging, "README.md", "# App\n")
        code, md, data, _ = run_preview("--root", self.root, "--staging", self.staging)
        e = entry(data, "README.md")
        self.assertEqual(e["action"], "Sem alteracao")
        self.assertEqual(e["diff"], "")

    def test_delete_via_flag_and_manifest(self):
        write(self.root, "lixo.log", "linha\n")
        write(self.root, "temp.bak", "x\n")
        write(self.staging, "_DELETE.txt", "# remocoes\ntemp.bak\n")
        code, md, data, _ = run_preview("--root", self.root, "--staging", self.staging,
                                        "--delete", "lixo.log")
        self.assertEqual(entry(data, "lixo.log")["action"], "Remover")
        self.assertEqual(entry(data, "temp.bak")["action"], "Remover")
        self.assertIn("-linha", entry(data, "lixo.log")["diff"])
        self.assertTrue(os.path.exists(os.path.join(self.root, "lixo.log")),
                        "a previa nao pode remover nada")

    def test_secrets_are_masked_in_diff(self):
        write(self.staging, ".env.example", "API_TOKEN=%s\n" % FAKE_TOKEN)
        code, md, data, err = run_preview("--root", self.root, "--staging", self.staging)
        self.assertEqual(code, 0, err)
        self.assertNotIn(FAKE_TOKEN, md)
        self.assertNotIn(FAKE_TOKEN, json.dumps(data, ensure_ascii=False))
        self.assertIn("***", entry(data, ".env.example")["diff"])

    def test_placeholders_are_not_masked(self):
        write(self.staging, ".env.example", "API_TOKEN=<seu-token>\n")
        code, md, data, _ = run_preview("--root", self.root, "--staging", self.staging)
        self.assertIn("<seu-token>", entry(data, ".env.example")["diff"])

    def test_binary_file_diff_is_omitted_gracefully(self):
        write(self.root, "logo.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 512)
        write(self.staging, "logo.png", b"\x89PNG\r\n\x1a\n" + b"\x01" * 512)
        code, md, data, _ = run_preview("--root", self.root, "--staging", self.staging)
        e = entry(data, "logo.png")
        self.assertEqual(e["diff"], "")
        self.assertIn("bin", e["note"].lower())

    def test_paths_with_spaces_and_utf8(self):
        write(self.staging, u"pasta com espaço/notas ação.md", u"# ação\ncontéudo\n")
        code, md, data, err = run_preview("--root", self.root, "--staging", self.staging)
        self.assertEqual(code, 0, err)
        e = entry(data, u"pasta com espaço/notas ação.md")
        self.assertIsNotNone(e)
        self.assertIn(u"+# ação", e["diff"])
        self.assertTrue(all("\\" not in x["path"] for x in data["entries"]))

    def test_commands_file_is_listed_separately(self):
        write(self.staging, ".gitignore", "dist/\n")
        cmds = os.path.join(self.tmp, "cmds.sh")
        with open(cmds, "w", encoding="utf-8") as fh:
            fh.write("git init -b main\ngit add .gitignore\n")
        code, md, data, _ = run_preview("--root", self.root, "--staging", self.staging,
                                        "--commands", cmds)
        self.assertEqual(data["commands"], ["git init -b main", "git add .gitignore"])
        self.assertIn("## Comandos propostos", md)
        self.assertIn("git init -b main", md)

    def test_missing_staging_fails_clearly(self):
        code, md, data, err = run_preview("--root", self.root, "--staging",
                                          os.path.join(self.tmp, "nao-existe"))
        self.assertEqual(code, 2)
        self.assertIn("Previa nao gerada", err)

    def test_staging_inside_root_is_rejected(self):
        inside = os.path.join(self.root, "staging")
        os.makedirs(inside)
        write(inside, "x.txt", "a\n")
        code, md, data, err = run_preview("--root", self.root, "--staging", inside)
        self.assertEqual(code, 2)
        self.assertIn("dentro da raiz", err)

    def test_bad_commands_file_fails_clearly(self):
        write(self.staging, "a.txt", "a\n")
        code, md, data, err = run_preview("--root", self.root, "--staging", self.staging,
                                          "--commands", os.path.join(self.tmp, "nope.sh"))
        self.assertEqual(code, 2)
        self.assertIn("Previa nao gerada", err)

    def test_empty_staging_reports_no_changes(self):
        code, md, data, err = run_preview("--root", self.root, "--staging", self.staging)
        self.assertEqual(code, 0, err)
        self.assertEqual(data["entries"], [])
        self.assertIn("Nenhuma alteracao proposta", md)


if __name__ == "__main__":
    unittest.main(verbosity=2)
