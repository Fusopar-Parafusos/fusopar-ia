#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testes do audit_repository.py.

Todos os projetos de teste sao criados em diretorios temporarios. Nenhum arquivo
do repositorio da skill (incluindo tests/fixtures) e modificado.

Rodar:
    python -m unittest discover -s tests -v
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
AUDIT = os.path.join(SCRIPTS_DIR, "audit_repository.py")

sys.path.insert(0, SCRIPTS_DIR)
import audit_repository as ar  # noqa: E402

EXIT_READY, EXIT_WARN, EXIT_BLOCKED, EXIT_ERROR = 0, 10, 20, 2

GIT = shutil.which("git")

# Valores sinteticos montados em tempo de execucao. Nenhum literal com forma de
# segredo fica gravado nos arquivos da skill: assim a propria skill passa na sua
# auditoria e nao e sinalizada por scanners externos.
FAKE_GH_TOKEN = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
FAKE_AWS_ID = "AKIA" + "IOSFODNN7EXAMPLE"[:16]
FAKE_DB_PASSWORD = "hun" + "ter2" + "SuperSecreta"
_PK = "PRIVATE KEY"
FAKE_PRIVATE_KEY = ("-----BEGIN RSA %s-----\n" % _PK) + "MIIEow" + "x" * 60 + \
                   ("\n-----END RSA %s-----\n" % _PK)
GH_URL_TEMPLATE = "https://%s:%s@github.com/%s.git"


def run_audit(root, *extra):
    cmd = [sys.executable, AUDIT, root, "--format", "both"] + list(extra)
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, encoding="utf-8", errors="replace", timeout=300)
    out = proc.stdout
    marker = "<!-- JSON -->"
    md, _, raw_json = out.partition(marker)
    data = json.loads(raw_json) if raw_json.strip() else {}
    return proc.returncode, md, data, proc.stderr


def write(root, rel, content, encoding="utf-8"):
    path = os.path.join(root, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(rel) else None
    mode = "wb" if isinstance(content, bytes) else "w"
    kwargs = {} if isinstance(content, bytes) else {"encoding": encoding, "newline": ""}
    with open(path, mode, **kwargs) as fh:
        fh.write(content)
    return path


def git(root, *args, check=True):
    cmd = [GIT, "-c", "user.email=test@example.invalid", "-c", "user.name=Test",
           "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false"] + list(args)
    proc = subprocess.run(cmd, cwd=root, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, encoding="utf-8",
                          errors="replace", timeout=120)
    if check and proc.returncode != 0:
        raise AssertionError("git %s falhou: %s" % (args, proc.stderr))
    return proc


def snapshot(root):
    """Hash de todos os arquivos, para provar que a auditoria nao escreve."""
    result = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace("\\", "/")
            try:
                with open(full, "rb") as fh:
                    result[rel] = hashlib.sha256(fh.read()).hexdigest()
            except OSError:
                result[rel] = "unreadable"
    return result


def findings_by_id(data, fid):
    return [f for f in data.get("findings", []) if f["id"] == fid]


def has_blocker(data, category=None):
    for f in data.get("findings", []):
        if f["severity"] == "blocker" and (category is None or f["category"] == category):
            return True
    return False


class TempProject(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="prepgit test ")  # com espaco no caminho
        self.root = os.path.join(self.tmp, "meu projeto")
        os.makedirs(self.root)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestUnitHelpers(unittest.TestCase):
    def test_mask_never_returns_full_value(self):
        for value in ("abc", "abcdef", FAKE_GH_TOKEN, FAKE_AWS_ID):
            masked = ar.mask_secret(value)
            self.assertNotIn(value, masked)
            if len(value) > 6:
                self.assertTrue(masked.startswith(value[:3]))

    def test_mask_url_hides_credentials(self):
        url = GH_URL_TEMPLATE % ("user", FAKE_GH_TOKEN, "org/repo")
        masked = ar.mask_url(url)
        self.assertNotIn(FAKE_GH_TOKEN, masked)
        self.assertNotIn("user", masked)
        self.assertIn("github.com/org/repo.git", masked)

    def test_placeholder_detection(self):
        for value in ("<TOKEN>", "${API_KEY}", "changeme", "xxxxxx",
                      "your-token-here", "REPLACE_ME", "123456"):
            self.assertTrue(ar.looks_placeholder(value), value)
        self.assertFalse(ar.looks_placeholder(FAKE_GH_TOKEN))

    def test_posix_paths(self):
        self.assertEqual(ar.posix("a\\b\\c.txt"), "a/b/c.txt")


class TestScenario1SafeNewProject(TempProject):
    def test_new_project_without_git_is_not_blocked(self):
        write(self.root, "README.md", "# Projeto\n\nDescricao.\n")
        write(self.root, ".gitignore", "node_modules/\ndist/\n.env\n")
        write(self.root, "package.json",
              json.dumps({"name": "app", "version": "1.0.0",
                          "scripts": {"test": "vitest", "build": "vite build"}}))
        write(self.root, "src/index.js", "export const hello = () => 'oi';\n")

        before = snapshot(self.root)
        code, md, data, err = run_audit(self.root)
        self.assertEqual(snapshot(self.root), before, "auditoria alterou o projeto")

        self.assertIn(code, (EXIT_READY, EXIT_WARN), md)
        self.assertEqual(data["decision"], "APTO PARA ENVIO")
        self.assertFalse(has_blocker(data))
        self.assertTrue(findings_by_id(data, "git-absent"),
                        "deveria detectar que nao ha repositorio Git")
        self.assertIn("node", data["stack"]["languages"])
        self.assertIn("test", data["stack"]["commands"])
        self.assertIn("src/index.js", data["publish_set"]["sample"])


class TestScenario2EnvWithToken(TempProject):
    def test_env_with_token_blocks_and_masks(self):
        write(self.root, "README.md", "# App\n")
        write(self.root, ".env", "API_TOKEN=%s\nDB_PASSWORD=%s\n" % (
            FAKE_GH_TOKEN, FAKE_DB_PASSWORD))
        write(self.root, ".env.example", "API_TOKEN=<seu-token>\nDB_PASSWORD=changeme\n")
        write(self.root, "app.py", "import os\nprint(os.environ['API_TOKEN'])\n")
        write(self.root, "requirements.txt", "flask\n")

        code, md, data, err = run_audit(self.root)
        self.assertEqual(code, EXIT_BLOCKED, md)
        self.assertEqual(data["decision"], "BLOQUEADO PARA ENVIO")
        self.assertTrue(has_blocker(data, "segredo"))

        # o valor nunca pode aparecer integralmente em nenhuma saida
        self.assertNotIn(FAKE_GH_TOKEN, md)
        self.assertNotIn(FAKE_GH_TOKEN, json.dumps(data, ensure_ascii=False))
        self.assertNotIn(FAKE_GH_TOKEN, err)

        # arquivo sensivel por nome tambem detectado, com recomendacao correta
        sensitive = findings_by_id(data, "sensitive-file")
        self.assertTrue(any(f["path"] == ".env" for f in sensitive))
        joined = json.dumps(data, ensure_ascii=False)
        self.assertIn("rotacionar", joined.lower())
        self.assertIn("gitignore n", joined.lower())  # "gitignore NAO desrastreia"

        # .env.example com placeholders nao deve ser bloqueador
        example = [f for f in data["findings"] if f["path"] == ".env.example"
                   and f["severity"] == "blocker"]
        self.assertEqual(example, [])

    def test_real_value_in_env_example_is_blocker(self):
        write(self.root, ".env.example", "API_TOKEN=%s\n" % FAKE_GH_TOKEN)
        code, md, data, _ = run_audit(self.root)
        self.assertEqual(code, EXIT_BLOCKED, md)
        self.assertTrue(any(f["path"] == ".env.example" and f["severity"] == "blocker"
                            for f in data["findings"]))
        self.assertNotIn(FAKE_GH_TOKEN, md)

    def test_private_key_is_blocker(self):
        write(self.root, "certs/server.pem", FAKE_PRIVATE_KEY)
        code, md, data, _ = run_audit(self.root)
        self.assertEqual(code, EXIT_BLOCKED, md)
        self.assertTrue(any("PRIVATE KEY" not in f.get("evidence", "")
                            or "***" in f.get("evidence", "")
                            for f in data["findings"]))


@unittest.skipUnless(GIT, "git nao instalado")
class TestScenario3ExistingRepoMixedChanges(TempProject):
    def test_separates_staged_from_unstaged(self):
        write(self.root, "README.md", "# App\n")
        write(self.root, "feature.py", "def a():\n    return 1\n")
        write(self.root, "other.py", "def b():\n    return 2\n")
        git(self.root, "init", "-b", "main")
        git(self.root, "add", "README.md", "feature.py", "other.py")
        git(self.root, "commit", "-m", "base")

        write(self.root, "feature.py", "def a():\n    return 42  # funcionalidade\n")
        write(self.root, ".gitignore", "__pycache__/\n")
        git(self.root, "add", ".gitignore")

        code, md, data, _ = run_audit(self.root)
        self.assertTrue(data["git"]["is_repo"])
        self.assertEqual(data["git"]["branch"], "main")
        self.assertIn(".gitignore", data["git"]["staged"])
        self.assertIn("feature.py", data["git"]["modified"])
        self.assertNotIn("feature.py", data["git"]["staged"])
        self.assertTrue(findings_by_id(data, "git-preexisting-stage"))
        self.assertTrue(findings_by_id(data, "git-mixed-changes"))
        self.assertIn(code, (EXIT_WARN, EXIT_BLOCKED), md)

    def test_unmerged_conflict_blocks(self):
        write(self.root, "f.txt", "base\n")
        git(self.root, "init", "-b", "main")
        git(self.root, "add", "f.txt")
        git(self.root, "commit", "-m", "base")
        git(self.root, "checkout", "-b", "outra")
        write(self.root, "f.txt", "outra\n")
        git(self.root, "commit", "-am", "outra")
        git(self.root, "checkout", "main")
        write(self.root, "f.txt", "main\n")
        git(self.root, "commit", "-am", "main")
        git(self.root, "merge", "outra", check=False)  # conflito esperado

        code, md, data, _ = run_audit(self.root)
        self.assertEqual(code, EXIT_BLOCKED, md)
        self.assertTrue(findings_by_id(data, "git-unmerged") or
                        findings_by_id(data, "git-in-progress"))


class TestScenario4HugeFile(TempProject):
    def test_file_over_100mib_blocks(self):
        write(self.root, "README.md", "# App\n")
        big = os.path.join(self.root, "modelo.bin")
        with open(big, "wb") as fh:  # arquivo esparso: rapido, sem gravar 101 MiB
            fh.truncate(101 * 1024 * 1024)

        code, md, data, _ = run_audit(self.root)
        self.assertEqual(code, EXIT_BLOCKED, md)
        block = findings_by_id(data, "size-block")
        self.assertTrue(block)
        rec = block[0]["recommendation"].lower()
        self.assertIn("lfs", rec)
        self.assertIn("release", rec)
        self.assertIn("aprova", rec)  # nao migrar automaticamente


@unittest.skipUnless(GIT, "git nao instalado")
class TestScenario5SecretInHistory(TempProject):
    def test_secret_in_history_blocks_even_after_deletion(self):
        write(self.root, "README.md", "# App\n")
        write(self.root, ".env", "TOKEN=%s\n" % FAKE_GH_TOKEN)
        git(self.root, "init", "-b", "main")
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", "oops")
        os.remove(os.path.join(self.root, ".env"))
        write(self.root, ".gitignore", ".env\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-m", "remove env")

        code, md, data, _ = run_audit(self.root)
        self.assertEqual(code, EXIT_BLOCKED, md)
        hist = findings_by_id(data, "history-secret-file")
        self.assertTrue(hist, "segredo no historico deveria bloquear")
        rec = hist[0]["recommendation"].lower()
        self.assertIn("rotacionar", rec)
        self.assertIn("aprovacao explicita", rec)
        self.assertIn("NAO remove o segredo do historico", hist[0]["detail"])
        self.assertNotIn(FAKE_GH_TOKEN, md)


class TestScenario6Monorepo(TempProject):
    def test_detects_workspaces_and_packages(self):
        write(self.root, "package.json", json.dumps(
            {"name": "mono", "private": True, "workspaces": ["packages/*"]}))
        write(self.root, "pnpm-workspace.yaml", "packages:\n  - 'packages/*'\n")
        write(self.root, "packages/api/package.json", json.dumps({"name": "api"}))
        write(self.root, "packages/api/src/main.ts", "export const x = 1;\n")
        write(self.root, "packages/web/package.json", json.dumps({"name": "web"}))
        write(self.root, "README.md", "# mono\n")
        write(self.root, ".gitignore", "node_modules/\n")

        code, md, data, _ = run_audit(self.root)
        self.assertTrue(data["stack"]["monorepo"])
        self.assertTrue(findings_by_id(data, "monorepo"))
        self.assertIn("packages/api/src/main.ts", data["publish_set"]["sample"])
        self.assertFalse(has_blocker(data), md)

    def test_prunes_node_modules_but_keeps_source_named_dirs(self):
        write(self.root, "package.json", json.dumps({"name": "app"}))
        write(self.root, "node_modules/left-pad/index.js", "module.exports = 1;\n")
        write(self.root, "lib/util.js", "export const u = 1;\n")
        write(self.root, "vendor/legacy.js", "// codigo legado proprio\n")
        code, md, data, _ = run_audit(self.root)
        paths = data["publish_set"]["sample"]
        self.assertIn("lib/util.js", paths)
        self.assertIn("vendor/legacy.js", paths,
                      "vendor/ sem manifesto Go/PHP nao deve ser podado")
        self.assertFalse(any(p.startswith("node_modules/") for p in paths))
        pruned = [p["path"] for p in data["inventory"]["pruned_dirs"]]
        self.assertIn("node_modules", pruned)


@unittest.skipUnless(GIT, "git nao instalado")
class TestScenario7BadRemote(TempProject):
    def test_remote_with_credentials_blocks_and_is_masked(self):
        write(self.root, "README.md", "# App\n")
        git(self.root, "init", "-b", "main")
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", "base")
        git(self.root, "remote", "add", "origin",
            GH_URL_TEMPLATE % ("oauth2", FAKE_GH_TOKEN, "outra-org/outro-repo"))

        code, md, data, err = run_audit(self.root)
        self.assertEqual(code, EXIT_BLOCKED, md)
        self.assertTrue(findings_by_id(data, "remote-credentials"))
        self.assertNotIn(FAKE_GH_TOKEN, md)
        self.assertNotIn(FAKE_GH_TOKEN, json.dumps(data, ensure_ascii=False))
        self.assertNotIn(FAKE_GH_TOKEN, err)
        self.assertIn("github.com/outra-org/outro-repo.git",
                      data["git"]["remotes"][0]["url_masked"])

    def test_insecure_http_remote_warns(self):
        write(self.root, "README.md", "# App\n")
        git(self.root, "init", "-b", "main")
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", "base")
        git(self.root, "remote", "add", "origin", "http://git.interno/proj.git")
        code, md, data, _ = run_audit(self.root)
        self.assertTrue(findings_by_id(data, "remote-insecure"), md)


class TestScenario8PlatformEdges(TempProject):
    def test_utf8_spaces_binary_and_unreadable(self):
        write(self.root, "README.md", u"# Projeto ação\n\nAcentuação e emoji ✓\n")
        write(self.root, "pasta com espaço/arquivo com espaço.py",
              u"# comentário com acento\nvalor = 'ç'\n")
        write(self.root, "assets/logo.png", b"\x89PNG\r\n\x1a\n" + os.urandom(2048))
        write(self.root, ".gitignore", "*.pyc\n")

        no_perm = write(self.root, "sem-permissao.cfg",
                        "token=%s\n" % ("abc" + "12345678"))
        try:
            os.chmod(no_perm, 0)
        except OSError:
            pass

        before = snapshot(self.root)
        code, md, data, err = run_audit(self.root)
        self.assertEqual(snapshot(self.root), before)
        self.assertNotEqual(code, EXIT_ERROR, err)
        paths = data["publish_set"]["sample"]
        self.assertIn(u"pasta com espaço/arquivo com espaço.py", paths)
        self.assertIn("assets/logo.png", paths)
        self.assertTrue(all("\\" not in p for p in paths), "caminhos devem usar /")
        try:
            os.chmod(no_perm, 0o600)
        except OSError:
            pass

    def test_case_collision_detected_when_filesystem_allows(self):
        write(self.root, "Config.json", "{}\n")
        p2 = os.path.join(self.root, "config.json")
        if os.path.exists(p2):
            self.skipTest("sistema de arquivos case-insensitive")
        write(self.root, "config.json", "{}\n")
        code, md, data, _ = run_audit(self.root)
        self.assertTrue(findings_by_id(data, "case-collision"), md)

    def test_external_symlink_is_not_followed(self):
        outside_dir = os.path.join(self.tmp, "fora")
        os.makedirs(outside_dir)
        secret_outside = os.path.join(outside_dir, "segredo.txt")
        with open(secret_outside, "w", encoding="utf-8") as fh:
            fh.write("TOKEN=%s\n" % FAKE_GH_TOKEN)
        link = os.path.join(self.root, "link-externo.txt")
        try:
            os.symlink(secret_outside, link)
        except (OSError, NotImplementedError, AttributeError):
            self.skipTest("sem permissao para criar symlink neste sistema")

        write(self.root, "README.md", "# App\n")
        code, md, data, err = run_audit(self.root)
        self.assertNotIn(FAKE_GH_TOKEN, md)
        self.assertNotIn(FAKE_GH_TOKEN, json.dumps(data, ensure_ascii=False))
        self.assertTrue(findings_by_id(data, "symlink-external"), md)
        self.assertFalse(any(p == "link-externo.txt"
                             for p in data["publish_set"]["sample"]))

    def test_runs_without_git_in_path(self):
        write(self.root, "README.md", "# App\n")
        write(self.root, "main.go", "package main\n")
        write(self.root, "go.mod", "module exemplo\n")
        empty = os.path.join(self.tmp, "path-vazio")
        os.makedirs(empty, exist_ok=True)
        env = dict(os.environ)
        env["PATH"] = empty
        proc = subprocess.run(
            [sys.executable, AUDIT, self.root, "--format", "json"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            encoding="utf-8", errors="replace", env=env, timeout=300)
        self.assertNotEqual(proc.returncode, EXIT_ERROR, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertFalse(data["git"]["git_available"])
        self.assertTrue(any(c["check"] == "git" for c in data["checks_skipped"]))
        self.assertTrue(findings_by_id(data, "git-missing"))

    def test_reports_when_gh_missing_as_not_verified(self):
        write(self.root, "README.md", "# App\n")
        code, md, data, _ = run_audit(self.root)
        ids = {f["id"] for f in data["findings"]}
        self.assertTrue({"gh-missing", "gh-present"} & ids)
        self.assertIn("Verificacoes NAO executadas", md)


class TestOptionsAndOutputs(TempProject):
    def test_exclude_and_no_content_scan(self):
        write(self.root, "README.md", "# App\n")
        write(self.root, "dados/relatorio.csv", "nome,cpf\nx,1\n")
        write(self.root, "config.ini", "password=%s\n" % FAKE_GH_TOKEN)

        code, md, data, _ = run_audit(self.root, "--exclude", "dados",
                                      "--no-content-scan")
        self.assertFalse(any(p.startswith("dados/")
                             for p in data["publish_set"]["sample"]))
        self.assertTrue(any(c["check"].startswith("conteudo")
                            for c in data["checks_skipped"]))
        self.assertNotIn(FAKE_GH_TOKEN, md)

    def test_json_only_is_valid_json(self):
        write(self.root, "README.md", "# App\n")
        proc = subprocess.run([sys.executable, AUDIT, self.root, "--json"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, encoding="utf-8", errors="replace")
        data = json.loads(proc.stdout)
        self.assertEqual(data["tool"], "audit_repository.py")
        self.assertIn("disclaimer", data)
        self.assertIn("Gitleaks", data["disclaimer"])

    def test_invalid_root_returns_error_code(self):
        proc = subprocess.run(
            [sys.executable, AUDIT, os.path.join(self.tmp, "nao-existe")],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            encoding="utf-8", errors="replace")
        self.assertEqual(proc.returncode, EXIT_ERROR)
        self.assertIn("Raiz inexistente", proc.stderr)

    def test_markdown_has_report_sections(self):
        write(self.root, "README.md", "# App\n")
        code, md, data, _ = run_audit(self.root)
        for section in ("# Auditoria do repositorio", "## Decisao preliminar",
                        "## Resumo", "## Bloqueadores", "## Alertas e ressalvas",
                        "## Arquivos que seriam incluidos",
                        "## Verificacoes executadas"):
            self.assertIn(section, md)


@unittest.skipUnless(GIT, "git nao instalado")
class TestGitignoreBehaviour(TempProject):
    def test_ignored_env_is_warning_not_blocker_but_tracked_env_blocks(self):
        write(self.root, "README.md", "# App\n")
        write(self.root, ".gitignore", ".env\n")
        write(self.root, ".env", "TOKEN=%s\n" % FAKE_GH_TOKEN)
        git(self.root, "init", "-b", "main")
        git(self.root, "add", "README.md", ".gitignore")
        git(self.root, "commit", "-m", "base")

        code, md, data, _ = run_audit(self.root)
        env_findings = [f for f in data["findings"] if f["path"] == ".env"]
        self.assertTrue(env_findings)
        self.assertTrue(any(f["severity"] == "warning" for f in env_findings))
        self.assertTrue(findings_by_id(data, "gitignore-covers"))
        self.assertNotIn(FAKE_GH_TOKEN, md)

        # agora rastreado a forca: deve virar bloqueador
        git(self.root, "add", "-f", ".env")
        code2, md2, data2, _ = run_audit(self.root)
        self.assertEqual(code2, EXIT_BLOCKED, md2)
        self.assertTrue(any(f["path"] == ".env" and f["severity"] == "blocker"
                            for f in data2["findings"]))
        self.assertNotIn(FAKE_GH_TOKEN, md2)

    def test_broad_rule_and_ignored_lockfile_warn(self):
        write(self.root, "README.md", "# App\n")
        write(self.root, "package.json", json.dumps({"name": "a"}))
        write(self.root, "package-lock.json", "{}\n")
        write(self.root, ".gitignore", "*\n!README.md\npackage-lock.json\n")
        git(self.root, "init", "-b", "main")
        code, md, data, _ = run_audit(self.root)
        self.assertTrue(findings_by_id(data, "gitignore-broad"), md)
        self.assertTrue(findings_by_id(data, "gitignore-lockfile"), md)
        self.assertTrue(findings_by_id(data, "gitignore-negations"), md)


class TestFixturesUntouched(unittest.TestCase):
    def test_audit_of_skill_itself_does_not_modify_it(self):
        skill_root = os.path.abspath(os.path.join(TESTS_DIR, os.pardir))
        before = snapshot(skill_root)
        code, md, data, err = run_audit(skill_root)
        self.assertEqual(snapshot(skill_root), before,
                         "a auditoria nao pode modificar a propria skill")
        self.assertNotEqual(code, EXIT_ERROR, err)
        self.assertNotIn(FAKE_GH_TOKEN, md)


if __name__ == "__main__":
    unittest.main(verbosity=2)
