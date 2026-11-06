#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Auditoria SOMENTE LEITURA de um projeto antes de enviá-lo para Git/GitHub.

Nao modifica nenhum arquivo do projeto, nao executa comandos de rede, nao altera
configuracao de Git e nao segue symlink para fora da raiz.

Esta e uma triagem previa: NAO substitui scanners profissionais de seguranca
(Gitleaks, TruffleHog, GitHub secret scanning).

Uso:
    python audit_repository.py [RAIZ] [--format markdown|json|both]
                               [--exclude GLOB ...] [--max-scan-bytes N]
                               [--max-files N] [--no-content-scan]
                               [--history-commits N]

Codigos de saida:
    0   APTO PARA ENVIO
    10  APTO COM RESSALVAS
    20  BLOQUEADO PARA ENVIO
    2   erro de uso ou execucao
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field, asdict

VERSION = "1.0.0"

EXIT_READY = 0
EXIT_WARN = 10
EXIT_BLOCKED = 20
EXIT_ERROR = 2

BLOCKER = "blocker"
WARNING = "warning"
INFO = "info"
SEV_ORDER = {BLOCKER: 0, WARNING: 1, INFO: 2}

MIB = 1024 * 1024
SIZE_REVIEW = 10 * MIB
SIZE_STRONG = 50 * MIB
SIZE_BLOCK = 100 * MIB

DEFAULT_MAX_SCAN_BYTES = MIB
DEFAULT_MAX_FILES = 20000
DEFAULT_HISTORY_COMMITS = 2000
GIT_TIMEOUT = 90

# ---------------------------------------------------------------------------
# Diretorios podados
# ---------------------------------------------------------------------------

# Podados sempre: nunca contem codigo-fonte proprio do projeto.
PRUNE_ALWAYS = {
    ".git", ".hg", ".svn",
    "node_modules", "bower_components", "jspm_packages",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox",
    ".nox", ".eggs", "site-packages", ".ipynb_checkpoints",
    ".next", ".nuxt", ".svelte-kit", ".turbo", ".parcel-cache", ".angular",
    ".astro", ".vercel", ".netlify", ".serverless",
    ".gradle", ".terraform", ".dart_tool", ".expo", ".cxx",
    ".idea", ".vs", ".vscode-test", ".fleet",
    ".venv", "venv", ".conda",
    ".cache", ".yarn", ".pnpm-store", ".nuget", ".m2", ".stack-work",
    ".sonar", ".scannerwork", ".husky/_",
}

# Podados apenas se a stack detectada indicar que sao artefatos gerados.
PRUNE_IF_STACK = {
    "vendor": {"go", "php"},
    "bin": {"dotnet"},
    "obj": {"dotnet"},
    "target": {"rust", "java"},
    "build": {"node", "python", "java", "dotnet", "cmake"},
    "dist": {"node", "python"},
    "out": {"node", "dotnet", "java"},
    "coverage": {"node", "python", "dotnet"},
    "htmlcov": {"python"},
    "_build": {"elixir", "ocaml"},
    "deps": {"elixir"},
    "Pods": {"ios"},
    "DerivedData": {"ios"},
}

# Podado quando o diretorio contem este arquivo-marcador (virtualenv etc).
PRUNE_MARKERS = {"pyvenv.cfg": "virtualenv Python"}

# ---------------------------------------------------------------------------
# Classificacao por nome de arquivo
# ---------------------------------------------------------------------------

SECRET_FILE_PATTERNS = [
    (".env", "arquivo de variaveis de ambiente"),
    (".env.*", "arquivo de variaveis de ambiente"),
    ("*.pem", "chave ou certificado PEM"),
    ("*.key", "chave privada"),
    ("*.pfx", "certificado com chave privada"),
    ("*.p12", "certificado com chave privada"),
    ("*.jks", "keystore Java"),
    ("*.keystore", "keystore"),
    ("*.ppk", "chave PuTTY"),
    ("id_rsa", "chave SSH privada"),
    ("id_dsa", "chave SSH privada"),
    ("id_ecdsa", "chave SSH privada"),
    ("id_ed25519", "chave SSH privada"),
    (".netrc", "credenciais de rede"),
    ("_netrc", "credenciais de rede"),
    (".npmrc", "credenciais de registry npm"),
    (".pypirc", "credenciais de registry PyPI"),
    ("NuGet.Config", "credenciais de registry NuGet"),
    ("nuget.config", "credenciais de registry NuGet"),
    ("settings.xml", "credenciais Maven (verificar)"),
    ("pip.conf", "configuracao de registry pip"),
    ("credentials", "arquivo de credenciais"),
    ("credentials.json", "arquivo de credenciais"),
    ("secrets.json", "arquivo de secrets"),
    ("secrets.yml", "arquivo de secrets"),
    ("secrets.yaml", "arquivo de secrets"),
    ("serviceaccount*.json", "service account de nuvem"),
    ("service-account*.json", "service account de nuvem"),
    ("*.kubeconfig", "kubeconfig"),
    ("kubeconfig", "kubeconfig"),
    (".htpasswd", "hashes de senha"),
    ("*.jwt", "token JWT"),
    ("*.publishsettings", "credenciais de publicacao Azure"),
    ("appsettings.*.local.json", "configuracao local com possiveis secrets"),
    ("local.settings.json", "configuracao local Azure Functions"),
]

# Arquivos de exemplo/template: nao sao segredos por natureza, mas devem ser
# verificados por conteudo (podem conter valor real por erro).
SECRET_FILE_EXEMPT = ("*.example", "*.sample", "*.template", "*.dist", "*.md")

GENERATED_FILE_PATTERNS = [
    ("*.log", "log", WARNING),
    ("*.tmp", "arquivo temporario", WARNING),
    ("*.temp", "arquivo temporario", WARNING),
    ("*.bak", "backup", WARNING),
    ("*.old", "backup", WARNING),
    ("*.orig", "resto de merge", WARNING),
    ("*.rej", "resto de patch", WARNING),
    ("*.swp", "arquivo do editor", WARNING),
    (".DS_Store", "arquivo do sistema operacional", WARNING),
    ("Thumbs.db", "arquivo do sistema operacional", WARNING),
    ("desktop.ini", "arquivo do sistema operacional", WARNING),
    ("*.pyc", "bytecode", WARNING),
    ("*.pyo", "bytecode", WARNING),
    ("*.class", "bytecode", WARNING),
    ("*.o", "objeto compilado", WARNING),
    ("*.obj", "objeto compilado", WARNING),
    ("*.dll", "binario compilado", WARNING),
    ("*.exe", "binario compilado", WARNING),
    ("*.so", "binario compilado", WARNING),
    ("*.dylib", "binario compilado", WARNING),
    ("*.pdb", "simbolos de debug", WARNING),
    ("*.sqlite", "banco de dados local", WARNING),
    ("*.sqlite3", "banco de dados local", WARNING),
    ("*.db", "banco de dados local", WARNING),
    ("*.mdb", "banco de dados local", WARNING),
    ("*.dump", "dump de banco", WARNING),
    ("*.sql", "script/dump SQL (verificar dados reais)", INFO),
    ("*.bacpac", "backup de banco", WARNING),
    ("*.zip", "arquivo compactado", INFO),
    ("*.rar", "arquivo compactado", INFO),
    ("*.7z", "arquivo compactado", INFO),
    ("*.tar", "arquivo compactado", INFO),
    ("*.tar.gz", "arquivo compactado", INFO),
    ("*.tgz", "arquivo compactado", INFO),
    ("*.csv", "planilha/dados (verificar dado pessoal)", INFO),
    ("*.tsv", "planilha/dados (verificar dado pessoal)", INFO),
    ("*.xlsx", "planilha (verificar dado pessoal)", INFO),
    ("*.xls", "planilha (verificar dado pessoal)", INFO),
    (".coverage", "relatorio de cobertura", WARNING),
    ("coverage.xml", "relatorio de cobertura", WARNING),
    ("lcov.info", "relatorio de cobertura", WARNING),
    ("npm-debug.log*", "log de gerenciador de pacotes", WARNING),
    ("yarn-error.log*", "log de gerenciador de pacotes", WARNING),
    ("pip-log.txt", "log de gerenciador de pacotes", WARNING),
]

# ---------------------------------------------------------------------------
# Padroes de conteudo
# ---------------------------------------------------------------------------

# (id, severidade_base, descricao, regex, grupo_do_valor)
SECRET_PATTERNS = [
    ("private-key", BLOCKER, "material de chave privada",
     re.compile(r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----"), 0),
    ("aws-access-key-id", BLOCKER, "AWS Access Key ID",
     re.compile(r"\b((?:AKIA|ASIA)[0-9A-Z]{16})\b"), 1),
    ("aws-secret", BLOCKER, "AWS Secret Access Key",
     re.compile(r"(?i)aws_?secret_?access_?key[\"'\s]{0,4}[:=]{1,2}[\"'\s]{0,4}"
                r"([A-Za-z0-9/+=]{40})"), 1),
    ("github-token", BLOCKER, "token do GitHub",
     re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{16,})\b"), 1),
    ("github-pat", BLOCKER, "personal access token do GitHub",
     re.compile(r"\b(github_pat_[A-Za-z0-9_]{20,})\b"), 1),
    ("slack-token", BLOCKER, "token do Slack",
     re.compile(r"\b(xox[abprs]-[A-Za-z0-9-]{10,})\b"), 1),
    ("google-api-key", BLOCKER, "chave de API Google",
     re.compile(r"\b(AIza[0-9A-Za-z_\-]{35})\b"), 1),
    ("openai-key", BLOCKER, "chave de API OpenAI",
     re.compile(r"\b(sk-(?:proj-)?[A-Za-z0-9_\-]{20,})\b"), 1),
    ("anthropic-key", BLOCKER, "chave de API Anthropic",
     re.compile(r"\b(sk-ant-[A-Za-z0-9_\-]{20,})\b"), 1),
    ("stripe-key", BLOCKER, "chave do Stripe",
     re.compile(r"\b((?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,})\b"), 1),
    ("sendgrid-key", BLOCKER, "chave do SendGrid",
     re.compile(r"\b(SG\.[A-Za-z0-9_\-]{16,}\.[A-Za-z0-9_\-]{16,})\b"), 1),
    ("jwt", WARNING, "token JWT",
     re.compile(r"\b(eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{6,})\b"), 1),
    ("url-with-credentials", BLOCKER, "URL com usuario e senha embutidos",
     re.compile(r"\b[a-zA-Z][a-zA-Z0-9+.\-]*://([^/\s:@\"']{1,64}):([^/\s:@\"']{1,120})@"), 2),
    ("authorization-header", BLOCKER, "header Authorization com credencial",
     re.compile(r"(?i)authorization\W{1,4}(?:Basic|Bearer)\s+([A-Za-z0-9._\-=/+]{12,})"), 1),
    ("npm-authtoken", BLOCKER, "authToken de registry npm",
     re.compile(r"(?i)_auth(?:Token)?\s*=\s*(\S{12,})"), 1),
    ("slack-webhook", BLOCKER, "webhook privado do Slack",
     re.compile(r"(https://hooks\.slack\.com/services/\S{10,})"), 1),
    ("discord-webhook", BLOCKER, "webhook privado do Discord",
     re.compile(r"(https://discord(?:app)?\.com/api/webhooks/\S{10,})"), 1),
    ("connection-string", BLOCKER, "connection string com senha",
     re.compile(r"(?i)(?:password|pwd)\s*=\s*([^;\s\"']{4,})\s*;?", re.I), 1),
    ("azure-client-secret", BLOCKER, "client secret",
     re.compile(r"(?i)client_?secret[\"'\s]{0,4}[:=]{1,2}>?[\"'\s]{0,4}"
                r"([A-Za-z0-9._~\-]{12,})"), 1),
    # Exige separador de atribuicao real (: ou =). Espaco nao conta: senao
    # prosa como "secret scanning" ou "--show-token (proibido)" viraria achado.
    ("generic-credential", WARNING, "credencial em atribuicao",
     re.compile(r"(?i)\b(?:password|passwd|senha|secret|token|api[_-]?key|apikey|"
                r"access[_-]?key|auth[_-]?token|private[_-]?key)\b"
                r"[\"'\s]{0,4}[:=]{1,2}>?[\"'\s]{0,4}"
                r"([^\s\"'#;,)}\]]{8,})"), 1),
]

PLACEHOLDER_RE = re.compile(
    r"^(?:"
    r"x{3,}|\*{3,}|\.{3,}|_{3,}|-{3,}|"
    r"<[^>]*>|\{\{[^}]*\}\}|\$\{[^}]*\}|%[A-Za-z_]+%|\$[A-Za-z_][A-Za-z0-9_]*|"
    r"(?:your|my|the)[_\-. ]?.*|"
    r"change[_\-]?me|placeholder|replace[_\-]?me|to[_\-]?be[_\-]?defined|"
    r"example.*|sample.*|dummy.*|fake.*|redacted|hidden|insert.*|"
    r"none|null|nil|undefined|empty|true|false|localhost|"
    r"password|secret|token|apikey|api[_-]key|key|value|"
    r"\d{1,6}|[0-9.]+"
    r")$", re.I)

# Marcadores de template/format-string dentro do valor (nao e credencial real).
FORMAT_PLACEHOLDER_RE = re.compile(
    r"%[sdifr]|%\([A-Za-z_]+\)|\{\}|\{[A-Za-z0-9_.]*\}|\$\{|\$\(|<[A-Za-z_]|\\n|\\t")

TEXT_EXTENSIONS = {
    "", ".txt", ".md", ".rst", ".json", ".jsonc", ".json5", ".yaml", ".yml",
    ".toml", ".ini", ".cfg", ".conf", ".config", ".properties", ".env",
    ".py", ".pyi", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".vue",
    ".svelte", ".rb", ".php", ".go", ".rs", ".java", ".kt", ".kts", ".scala",
    ".cs", ".fs", ".vb", ".c", ".h", ".cc", ".cpp", ".hpp", ".m", ".mm",
    ".swift", ".dart", ".ex", ".exs", ".erl", ".hs", ".lua", ".pl", ".r",
    ".sh", ".bash", ".zsh", ".fish", ".ps1", ".psm1", ".psd1", ".bat", ".cmd",
    ".sql", ".graphql", ".gql", ".proto", ".tf", ".tfvars", ".hcl",
    ".html", ".htm", ".css", ".scss", ".sass", ".less", ".xml", ".xaml",
    ".csproj", ".fsproj", ".vbproj", ".sln", ".props", ".targets",
    ".gradle", ".sbt", ".cmake", ".mk", ".dockerfile", ".gitignore",
    ".gitattributes", ".editorconfig", ".npmrc", ".pypirc", ".netrc", ".log",
    ".csv", ".tsv", ".ipynb", ".plist", ".makefile",
}

ALWAYS_SCAN_NAMES = {
    "dockerfile", "makefile", "procfile", "jenkinsfile", "vagrantfile",
    "gemfile", "rakefile", "brewfile", "caddyfile", "justfile",
}

# ---------------------------------------------------------------------------
# Deteccao de stack
# ---------------------------------------------------------------------------

STACK_MARKERS = [
    ("node", ("package.json",)),
    ("python", ("pyproject.toml", "requirements.txt", "requirements-dev.txt",
                "Pipfile", "setup.py", "setup.cfg", "environment.yml")),
    ("dotnet", ("*.csproj", "*.sln", "*.fsproj", "*.vbproj",
                "Directory.Build.props")),
    ("java", ("pom.xml", "build.gradle", "build.gradle.kts",
              "settings.gradle", "settings.gradle.kts")),
    ("php", ("composer.json",)),
    ("go", ("go.mod",)),
    ("rust", ("Cargo.toml",)),
    ("ruby", ("Gemfile",)),
    ("elixir", ("mix.exs",)),
    ("docker", ("Dockerfile", "docker-compose.yml", "docker-compose.yaml",
                "compose.yml", "compose.yaml")),
    ("terraform", ("main.tf", "versions.tf", "providers.tf")),
    ("ios", ("Podfile", "*.xcodeproj", "*.xcworkspace")),
    ("android", ("gradlew", "gradlew.bat")),
    ("flutter", ("pubspec.yaml",)),
    ("cmake", ("CMakeLists.txt",)),
    ("ocaml", ("dune-project",)),
]

MONOREPO_MARKERS = ("pnpm-workspace.yaml", "lerna.json", "nx.json",
                    "turbo.json", "rush.json", "go.work", "Cargo.toml")

LOCKFILES = ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb",
             "poetry.lock", "Pipfile.lock", "uv.lock", "composer.lock",
             "Gemfile.lock", "Cargo.lock", "packages.lock.json", "go.sum")


# ---------------------------------------------------------------------------
# Utilitarios
# ---------------------------------------------------------------------------

def posix(path: str) -> str:
    return path.replace("\\", "/")


def mask_secret(value: str) -> str:
    """Mascara o valor: nunca devolve o segredo completo."""
    if value is None:
        return ""
    value = str(value)
    n = len(value)
    if n <= 6:
        return "*" * n + " (%d chars)" % n
    return value[:3] + "***" + " (%d chars)" % n


def mask_line(line: str, value: str, limit: int = 160) -> str:
    """Contexto seguro: linha com o valor substituido pela mascara."""
    line = line.replace("\t", " ").strip()
    if value:
        line = line.replace(value, mask_secret(value))
    if len(line) > limit:
        line = line[:limit] + "..."
    return line


def mask_url(url: str) -> str:
    """Mascara credenciais embutidas em URL de remoto."""
    return re.sub(
        r"://([^/\s:@]+)(:[^/\s:@]*)?@",
        lambda m: "://***%s@" % (":***" if m.group(2) else ""),
        url,
    )


def looks_placeholder(value: str) -> bool:
    v = (value or "").strip().strip("'\"")
    if not v:
        return True
    if FORMAT_PLACEHOLDER_RE.search(v):
        return True
    return bool(PLACEHOLDER_RE.match(v))


def matches_any(name: str, patterns) -> bool:
    low = name.lower()
    for pat in patterns:
        if fnmatch.fnmatch(low, pat.lower()):
            return True
    return False


def human_size(size: int) -> str:
    if size >= MIB:
        return "%.1f MiB" % (size / MIB)
    if size >= 1024:
        return "%.1f KiB" % (size / 1024)
    return "%d B" % size


@dataclass
class Finding:
    id: str
    severity: str
    category: str
    title: str
    detail: str = ""
    path: str = ""
    line: int = 0
    evidence: str = ""
    recommendation: str = ""


@dataclass
class Audit:
    root: str
    findings: list = field(default_factory=list)
    checks_run: list = field(default_factory=list)
    checks_skipped: list = field(default_factory=list)
    notes: list = field(default_factory=list)

    def add(self, **kw) -> None:
        self.findings.append(Finding(**kw))

    def ran(self, check: str) -> None:
        if check not in self.checks_run:
            self.checks_run.append(check)

    def skipped(self, check: str, reason: str) -> None:
        self.checks_skipped.append({"check": check, "reason": reason})


# ---------------------------------------------------------------------------
# Git (somente leitura)
# ---------------------------------------------------------------------------

class Git:
    def __init__(self, root: str):
        self.root = root
        self.exe = shutil.which("git")
        self.available = self.exe is not None
        self.errors = []

    def run(self, args):
        """Executa git somente leitura. Devolve (ok, stdout, stderr).

        Nao usa stdin: em modo texto no Windows o '\\n' e traduzido para '\\r\\n'
        e comandos como 'check-ignore --stdin' recebem o caminho com '\\r'.
        """
        if not self.available:
            return False, "", "git nao encontrado no PATH"
        cmd = [self.exe, "-c", "core.quotepath=off", "-c", "color.ui=false"] + args
        try:
            proc = subprocess.run(
                cmd, cwd=self.root,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding="utf-8", errors="replace",
                timeout=GIT_TIMEOUT,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            self.errors.append("%s: %s" % (" ".join(args), exc))
            return False, "", str(exc)
        return proc.returncode == 0, proc.stdout, proc.stderr

    def lines(self, args):
        ok, out, _ = self.run(args)
        if not ok:
            return []
        return [ln for ln in out.splitlines() if ln.strip()]


def collect_git(audit: Audit, root: str) -> dict:
    git = Git(root)
    info = {
        "git_available": git.available,
        "is_repo": False,
        "toplevel": None,
        "branch": None,
        "detached": False,
        "upstream": None,
        "ahead": 0,
        "behind": 0,
        "in_progress": [],
        "remotes": [],
        "tracked": [],
        "staged": [],
        "modified": [],
        "untracked": [],
        "unmerged": [],
        "ignored_entries": [],
        "recent_commits": [],
        "submodules": [],
        "lfs_installed": False,
        "lfs_attributes": False,
        "history_added_paths": [],
        "history_truncated": False,
    }

    if not git.available:
        audit.skipped("git", "binario git nao encontrado no PATH")
        audit.add(id="git-missing", severity=INFO, category="ambiente",
                  title="git nao encontrado no PATH",
                  detail="Verificacoes de Git, .gitignore efetivo e historico nao "
                         "foram executadas.",
                  recommendation="Instalar Git ou rodar a auditoria em ambiente com Git.")
        return info, git

    ok, out, _ = git.run(["rev-parse", "--is-inside-work-tree"])
    if not ok or out.strip() != "true":
        audit.ran("git: deteccao de repositorio")
        audit.add(id="git-absent", severity=INFO, category="git",
                  title="Projeto ainda nao e um repositorio Git",
                  detail="Nenhum historico ou .gitignore em vigor. Todo o conteudo "
                         "inventariado seria candidato ao primeiro commit.",
                  recommendation="Preparar .gitignore e arquivos minimos ANTES de "
                                 "propor git init -b main.")
        return info, git

    info["is_repo"] = True
    audit.ran("git: estado do repositorio")

    ok, out, _ = git.run(["rev-parse", "--show-toplevel"])
    if ok:
        info["toplevel"] = posix(os.path.abspath(out.strip()))

    ok, out, _ = git.run(["status", "--porcelain=v1", "-b", "--untracked-files=all"])
    if ok:
        for i, line in enumerate(out.splitlines()):
            if i == 0 and line.startswith("##"):
                header = line[2:].strip()
                m = re.match(r"^(?:No commits yet on )?(\S+?)(?:\.\.\.(\S+))?(?: \[(.*)\])?$",
                             header)
                if header.startswith("HEAD (no branch)"):
                    info["detached"] = True
                    info["branch"] = "HEAD (detached)"
                elif m:
                    info["branch"] = m.group(1)
                    info["upstream"] = m.group(2)
                    extra = m.group(3) or ""
                    ma = re.search(r"ahead (\d+)", extra)
                    mb = re.search(r"behind (\d+)", extra)
                    info["ahead"] = int(ma.group(1)) if ma else 0
                    info["behind"] = int(mb.group(1)) if mb else 0
                continue
            if len(line) < 4:
                continue
            xy, path = line[:2], line[3:].strip()
            if " -> " in path:
                path = path.split(" -> ")[-1]
            path = posix(path.strip('"'))
            if xy == "??":
                info["untracked"].append(path)
                continue
            if xy in ("DD", "AU", "UD", "UA", "DU", "AA", "UU"):
                info["unmerged"].append(path)
                continue
            if xy[0] not in " ?":
                info["staged"].append(path)
            if xy[1] not in " ?":
                info["modified"].append(path)

    info["tracked"] = [posix(p) for p in git.lines(["ls-files"])]
    info["ignored_entries"] = [
        posix(p) for p in git.lines(
            ["ls-files", "--others", "--ignored", "--exclude-standard", "--directory"])
    ][:2000]

    for line in git.lines(["remote", "-v"]):
        parts = line.split()
        if len(parts) >= 2:
            info["remotes"].append({
                "name": parts[0],
                "url_masked": mask_url(parts[1]),
                "has_credentials": bool(re.search(r"://[^/\s:@]+(:[^/\s:@]*)?@", parts[1])),
                "insecure_http": parts[1].startswith("http://")
                and "localhost" not in parts[1] and "127.0.0.1" not in parts[1],
                "kind": parts[2].strip("()") if len(parts) > 2 else "",
            })

    info["recent_commits"] = git.lines(["log", "--oneline", "--decorate", "-n", "10"])

    ok, out, _ = git.run(["rev-parse", "--git-dir"])
    git_dir = os.path.join(root, out.strip()) if ok and not os.path.isabs(out.strip()) \
        else (out.strip() if ok else "")
    for marker, label in (("MERGE_HEAD", "merge"), ("CHERRY_PICK_HEAD", "cherry-pick"),
                          ("REVERT_HEAD", "revert"), ("BISECT_LOG", "bisect"),
                          ("rebase-merge", "rebase"), ("rebase-apply", "rebase/am")):
        if git_dir and os.path.exists(os.path.join(git_dir, marker)):
            info["in_progress"].append(label)

    if os.path.exists(os.path.join(root, ".gitmodules")):
        info["submodules"] = git.lines(["submodule", "status"])

    ga = os.path.join(root, ".gitattributes")
    if os.path.exists(ga):
        try:
            with open(ga, "r", encoding="utf-8", errors="replace") as fh:
                info["lfs_attributes"] = "filter=lfs" in fh.read()
        except OSError:
            pass
    if shutil.which("git-lfs") or shutil.which("git-lfs.exe"):
        info["lfs_installed"] = True
    else:
        ok, out, _ = git.run(["lfs", "version"])
        info["lfs_installed"] = ok

    # Historico: caminhos que ja foram adicionados em algum commit de qualquer ref.
    ok, out, _ = git.run(["log", "--all", "--diff-filter=A", "--name-only",
                          "--pretty=format:", "-n", str(audit_history_limit[0])])
    if ok:
        audit.ran("git: historico (ultimos %d commits)" % audit_history_limit[0])
        paths = {posix(p.strip()) for p in out.splitlines() if p.strip()}
        info["history_added_paths"] = sorted(paths)[:5000]
        info["history_truncated"] = len(paths) > 5000
    else:
        audit.skipped("git: historico", "nao foi possivel ler git log (repositorio sem commits?)")

    return info, git


audit_history_limit = [DEFAULT_HISTORY_COMMITS]


# ---------------------------------------------------------------------------
# Stack
# ---------------------------------------------------------------------------

def detect_stack(root: str) -> dict:
    stack = {"languages": [], "manifests": [], "lockfiles": [], "monorepo": False,
             "workspaces": [], "commands": {}, "packages": []}
    try:
        top = os.listdir(root)
    except OSError:
        return stack
    top_lower = {name.lower(): name for name in top}

    def exists_pattern(pat: str):
        if any(ch in pat for ch in "*?["):
            for name in top:
                if fnmatch.fnmatch(name.lower(), pat.lower()):
                    return name
            return None
        return top_lower.get(pat.lower())

    for lang, markers in STACK_MARKERS:
        for pat in markers:
            found = exists_pattern(pat)
            if found:
                if lang not in stack["languages"]:
                    stack["languages"].append(lang)
                if found not in stack["manifests"]:
                    stack["manifests"].append(found)
    for lock in LOCKFILES:
        found = top_lower.get(lock.lower())
        if found:
            stack["lockfiles"].append(found)

    pkg = top_lower.get("package.json")
    if pkg:
        try:
            with open(os.path.join(root, pkg), "r", encoding="utf-8",
                      errors="replace") as fh:
                data = json.load(fh)
            scripts = data.get("scripts") or {}
            if isinstance(scripts, dict):
                for key in ("build", "test", "lint", "format", "typecheck",
                            "type-check", "check", "dev", "start"):
                    if key in scripts:
                        stack["commands"][key] = "npm run %s" % key
            ws = data.get("workspaces")
            if ws:
                stack["monorepo"] = True
                stack["workspaces"] = ws if isinstance(ws, list) else \
                    (ws.get("packages") if isinstance(ws, dict) else [])
        except (OSError, ValueError):
            pass

    for marker in MONOREPO_MARKERS:
        name = top_lower.get(marker.lower())
        if not name:
            continue
        if marker == "Cargo.toml":
            try:
                with open(os.path.join(root, name), "r", encoding="utf-8",
                          errors="replace") as fh:
                    if "[workspace]" in fh.read():
                        stack["monorepo"] = True
            except OSError:
                pass
        else:
            stack["monorepo"] = True

    py = top_lower.get("pyproject.toml")
    if py:
        try:
            with open(os.path.join(root, py), "r", encoding="utf-8",
                      errors="replace") as fh:
                content = fh.read()
            if "[tool.pytest" in content or "pytest" in content:
                stack["commands"].setdefault("test", "pytest")
            if "ruff" in content:
                stack["commands"].setdefault("lint", "ruff check .")
            if "black" in content:
                stack["commands"].setdefault("format", "black --check .")
            if "mypy" in content:
                stack["commands"].setdefault("typecheck", "mypy .")
        except OSError:
            pass
    if top_lower.get("makefile"):
        stack["commands"].setdefault("make", "make (ver targets no Makefile)")
    if "dotnet" in stack["languages"]:
        stack["commands"].setdefault("build", "dotnet build")
        stack["commands"].setdefault("test", "dotnet test")
    if "go" in stack["languages"]:
        stack["commands"].setdefault("build", "go build ./...")
        stack["commands"].setdefault("test", "go test ./...")
    if "rust" in stack["languages"]:
        stack["commands"].setdefault("build", "cargo build")
        stack["commands"].setdefault("test", "cargo test")

    return stack


# ---------------------------------------------------------------------------
# Inventario
# ---------------------------------------------------------------------------

def build_prune_set(stack: dict) -> set:
    langs = set(stack.get("languages") or [])
    prune = set(PRUNE_ALWAYS)
    for name, needed in PRUNE_IF_STACK.items():
        if langs & needed:
            prune.add(name)
    return prune


def inventory(audit: Audit, root: str, prune: set, extra_excludes,
              max_files: int) -> dict:
    result = {"files": [], "pruned_dirs": [], "symlinks": [], "nested_repos": [],
              "unreadable": [], "truncated": False, "total_bytes": 0,
              "kept_ambiguous_dirs": []}
    root_real = os.path.realpath(root)
    count = 0

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        rel_dir = posix(os.path.relpath(dirpath, root))
        rel_dir = "" if rel_dir == "." else rel_dir

        keep = []
        for d in sorted(dirnames):
            rel = posix(os.path.join(rel_dir, d)) if rel_dir else d
            full = os.path.join(dirpath, d)

            if os.path.islink(full):
                target = os.path.realpath(full)
                external = not (target == root_real or
                                target.startswith(root_real + os.sep))
                result["symlinks"].append({"path": rel, "target_external": external,
                                           "is_dir": True})
                continue  # nunca entra em symlink de diretorio

            if d == ".git" and rel_dir:
                result["nested_repos"].append(rel_dir)
                continue
            if d in prune:
                result["pruned_dirs"].append({"path": rel, "reason": "artefato/dependencia"})
                continue
            marker_hit = None
            for marker, label in PRUNE_MARKERS.items():
                if os.path.exists(os.path.join(full, marker)):
                    marker_hit = label
                    break
            if marker_hit:
                result["pruned_dirs"].append({"path": rel, "reason": marker_hit})
                continue
            if d in PRUNE_IF_STACK and d not in prune:
                result["kept_ambiguous_dirs"].append(rel)
            if matches_any(rel, extra_excludes) or matches_any(d, extra_excludes):
                result["pruned_dirs"].append({"path": rel, "reason": "--exclude"})
                continue
            keep.append(d)
        dirnames[:] = keep

        for name in sorted(filenames):
            rel = posix(os.path.join(rel_dir, name)) if rel_dir else name
            full = os.path.join(dirpath, name)
            if matches_any(rel, extra_excludes) or matches_any(name, extra_excludes):
                continue
            if count >= max_files:
                result["truncated"] = True
                return result
            if os.path.islink(full):
                target = os.path.realpath(full)
                external = not (target == root_real or
                                target.startswith(root_real + os.sep))
                result["symlinks"].append({"path": rel, "target_external": external,
                                           "is_dir": False})
                if external:
                    continue
            try:
                st = os.stat(full, follow_symlinks=False)
                size = st.st_size
            except OSError as exc:
                result["unreadable"].append({"path": rel, "error": exc.strerror or str(exc)})
                continue
            result["files"].append({"path": rel, "size": size})
            result["total_bytes"] += size
            count += 1

    return result


# ---------------------------------------------------------------------------
# Leitura segura de conteudo
# ---------------------------------------------------------------------------

def is_probably_text(path: str, size: int) -> bool:
    name = os.path.basename(path).lower()
    ext = os.path.splitext(name)[1]
    if name in ALWAYS_SCAN_NAMES or name.startswith("."):
        pass
    elif ext not in TEXT_EXTENSIONS:
        return False
    try:
        with open(path, "rb") as fh:
            chunk = fh.read(8192)
    except OSError:
        return False
    return b"\0" not in chunk


def read_text(path: str, max_bytes: int):
    """Devolve (texto, truncado) ou (None, False) se nao for legivel."""
    try:
        with open(path, "rb") as fh:
            raw = fh.read(max_bytes + 1)
    except OSError:
        return None, False
    truncated = len(raw) > max_bytes
    raw = raw[:max_bytes]
    if b"\0" in raw[:8192]:
        return None, False
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(enc), truncated
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace"), truncated


def scan_content(audit: Audit, root: str, files, publish_set, tracked, staged,
                 max_scan_bytes: int):
    """Procura padroes de segredo. Nunca imprime o valor completo."""
    scanned = 0
    for entry in files:
        rel, size = entry["path"], entry["size"]
        full = os.path.join(root, rel.replace("/", os.sep))
        if size > max_scan_bytes:
            continue
        if not is_probably_text(full, size):
            continue
        text, _ = read_text(full, max_scan_bytes)
        if text is None:
            continue
        scanned += 1
        lines = text.splitlines()
        seen = set()
        is_example = matches_any(os.path.basename(rel), ("*.example", "*.sample",
                                                         "*.template", "*.dist"))
        for idx, line in enumerate(lines[:20000], start=1):
            if len(line) > 4000:
                line = line[:4000]
            for pid, base_sev, label, rx, group in SECRET_PATTERNS:
                m = rx.search(line)
                if not m:
                    continue
                try:
                    value = m.group(group) if group else m.group(0)
                except IndexError:
                    value = m.group(0)
                key = (pid, rel)
                if key in seen:
                    continue
                seen.add(key)

                placeholder = looks_placeholder(value) and pid != "private-key"
                sev = base_sev
                if placeholder:
                    sev = INFO if not is_example else INFO
                elif is_example:
                    sev = BLOCKER
                elif rel in tracked or rel in staged:
                    sev = BLOCKER if base_sev != WARNING else WARNING
                elif rel not in publish_set:
                    sev = WARNING if base_sev == BLOCKER else INFO

                detail = label
                if placeholder:
                    detail += " (valor parece placeholder; confirmar com o usuario)"
                if is_example and not placeholder:
                    detail += " em arquivo de exemplo: valor real vazado por erro"
                if rel in tracked:
                    detail += " | arquivo JA RASTREADO pelo Git"
                elif rel in staged:
                    detail += " | arquivo JA NO STAGE"
                elif rel not in publish_set:
                    detail += " | arquivo nao seria enviado (ignorado), mas o segredo existe no disco"

                rec = ("Rotacionar/revogar a credencial e move-la para variavel de "
                       "ambiente ou cofre. .gitignore NAO desrastreia nem limpa "
                       "historico.")
                if is_example:
                    rec = "Substituir por placeholder seguro no arquivo de exemplo e rotacionar a credencial."

                audit.add(id="secret-%s" % pid, severity=sev, category="segredo",
                          title="Possivel %s" % label, detail=detail, path=rel,
                          line=idx, evidence=mask_line(line, value),
                          recommendation=rec)
    audit.ran("conteudo: varredura de padroes de segredo (%d arquivos)" % scanned)


# ---------------------------------------------------------------------------
# Classificacao de arquivos
# ---------------------------------------------------------------------------

def classify_files(audit: Audit, inv: dict, git_info: dict, publish_set, tracked,
                   staged, ignored_prefixes):
    for entry in inv["files"]:
        rel, size = entry["path"], entry["size"]
        name = os.path.basename(rel)
        published = rel in publish_set
        state = ("rastreado" if rel in tracked else
                 "no stage" if rel in staged else
                 "nao rastreado" if published else "ignorado/fora do escopo")

        # 1. Arquivos sensiveis por nome
        if not matches_any(name, SECRET_FILE_EXEMPT):
            for pat, label in SECRET_FILE_PATTERNS:
                if not fnmatch.fnmatch(name.lower(), pat.lower()):
                    continue
                if rel in tracked or rel in staged:
                    sev, extra = BLOCKER, "arquivo JA RASTREADO/NO STAGE pelo Git"
                elif published:
                    sev, extra = BLOCKER, "seria incluido no envio"
                else:
                    sev, extra = WARNING, "existe no disco, mas esta ignorado"
                audit.add(id="sensitive-file", severity=sev, category="segredo",
                          title="Arquivo sensivel: %s" % label, path=rel,
                          detail="%s (%s, %s)" % (extra, state, human_size(size)),
                          recommendation="Nao publicar. Ignorar o arquivo, publicar "
                                         "apenas um .example com placeholders e, se "
                                         "houver credencial real, rotacionar.")
                break

        # 2. Artefatos e arquivos indevidos
        for pat, label, base_sev in GENERATED_FILE_PATTERNS:
            if not fnmatch.fnmatch(name.lower(), pat.lower()):
                continue
            if not published:
                break  # ja esta ignorado: nada a fazer
            sev = base_sev
            if rel in tracked or rel in staged:
                sev = WARNING if base_sev == INFO else base_sev
            audit.add(id="inadequate-file", severity=sev, category="conteudo",
                      title="Arquivo provavelmente indevido: %s" % label, path=rel,
                      detail="%s, %s" % (state, human_size(size)),
                      recommendation="Ignorar no .gitignore; se ja estiver rastreado, "
                                     "propor git rm --cached como comando separado.")
            break

        # 3. Tamanho
        if size >= SIZE_BLOCK:
            audit.add(id="size-block", severity=BLOCKER, category="tamanho",
                      title="Arquivo acima de 100 MiB", path=rel,
                      detail="%s (%s). O GitHub rejeita arquivos desse tamanho no "
                             "Git comum." % (human_size(size), state),
                      recommendation="Excluir do repositorio, ou usar Git LFS, "
                                     "GitHub Release ou armazenamento externo. Nao "
                                     "instalar nem migrar para LFS sem aprovacao.")
        elif size >= SIZE_STRONG and published:
            audit.add(id="size-strong", severity=WARNING, category="tamanho",
                      title="Arquivo acima de 50 MiB", path=rel,
                      detail="%s (%s)" % (human_size(size), state),
                      recommendation="Avaliar Git LFS, release ou armazenamento externo.")
        elif size >= SIZE_REVIEW and published:
            audit.add(id="size-review", severity=INFO, category="tamanho",
                      title="Arquivo acima de 10 MiB", path=rel,
                      detail="%s (%s)" % (human_size(size), state),
                      recommendation="Confirmar se o arquivo precisa estar no repositorio.")


def check_case_collisions(audit: Audit, inv: dict):
    seen = {}
    for entry in inv["files"]:
        key = entry["path"].lower()
        seen.setdefault(key, []).append(entry["path"])
    for key, paths in seen.items():
        if len(paths) > 1:
            audit.add(id="case-collision", severity=WARNING, category="portabilidade",
                      title="Colisao de maiusculas/minusculas",
                      detail="Caminhos que colidem em sistemas case-insensitive "
                             "(Windows/macOS): %s" % ", ".join(paths),
                      path=paths[0],
                      recommendation="Renomear para nomes distintos antes de publicar.")
    audit.ran("portabilidade: colisao de caixa")


def check_line_endings(audit: Audit, root: str, inv: dict, has_gitattributes: bool):
    mixed = []
    checked = 0
    for entry in inv["files"]:
        if checked >= 400:
            break
        rel, size = entry["path"], entry["size"]
        if size > 512 * 1024:
            continue
        full = os.path.join(root, rel.replace("/", os.sep))
        if not is_probably_text(full, size):
            continue
        try:
            with open(full, "rb") as fh:
                raw = fh.read(256 * 1024)
        except OSError:
            continue
        checked += 1
        crlf = raw.count(b"\r\n")
        lf = raw.count(b"\n") - crlf
        if crlf and lf:
            mixed.append(rel)
    audit.ran("portabilidade: finais de linha (%d arquivos amostrados)" % checked)
    if mixed:
        audit.add(id="mixed-eol", severity=INFO, category="portabilidade",
                  title="Finais de linha inconsistentes",
                  detail="Arquivos com CRLF e LF misturados: %s%s" % (
                      ", ".join(mixed[:8]), " ..." if len(mixed) > 8 else ""),
                  recommendation="Avaliar .gitattributes com 'text=auto eol=lf'."
                  if not has_gitattributes else
                  "Revisar as regras de text/eol do .gitattributes existente.")


def check_git_state(audit: Audit, git_info: dict, inv: dict):
    if not git_info.get("is_repo"):
        return

    if git_info["unmerged"]:
        audit.add(id="git-unmerged", severity=BLOCKER, category="git",
                  title="Conflito Git nao resolvido",
                  detail="Arquivos em conflito: %s" % ", ".join(git_info["unmerged"][:20]),
                  recommendation="Resolver os conflitos antes de qualquer commit ou push.")
    if git_info["in_progress"]:
        audit.add(id="git-in-progress", severity=BLOCKER, category="git",
                  title="Operacao Git em andamento",
                  detail="Em andamento: %s" % ", ".join(git_info["in_progress"]),
                  recommendation="Concluir ou abortar a operacao (decisao do usuario) "
                                 "antes de prosseguir.")
    if git_info["detached"]:
        audit.add(id="git-detached", severity=WARNING, category="git",
                  title="HEAD desanexado (detached HEAD)",
                  detail="Commits feitos agora nao pertencem a nenhuma branch.",
                  recommendation="Criar/voltar para uma branch antes de commitar.")
    if git_info["behind"]:
        audit.add(id="git-behind", severity=BLOCKER, category="git",
                  title="Remoto esta a frente do local",
                  detail="behind %d commit(s) em relacao a %s" % (
                      git_info["behind"], git_info["upstream"]),
                  recommendation="Parar e apresentar as opcoes ao usuario (merge, "
                                 "rebase, branch nova). Nao executar pull/merge/rebase "
                                 "automaticamente.")
    if git_info["ahead"]:
        audit.add(id="git-ahead", severity=INFO, category="git",
                  title="Commits locais nao enviados",
                  detail="ahead %d commit(s) em relacao a %s" % (
                      git_info["ahead"], git_info["upstream"]),
                  recommendation="Revisar os commits antes do push.")
    if git_info["branch"] and not git_info["upstream"] and not git_info["detached"]:
        audit.add(id="git-no-upstream", severity=INFO, category="git",
                  title="Branch sem upstream",
                  detail="A branch '%s' nao tem upstream configurado." % git_info["branch"],
                  recommendation="Definir upstream no primeiro push, com aprovacao "
                                 "explicita (gate E).")
    if git_info["staged"]:
        audit.add(id="git-preexisting-stage", severity=WARNING, category="git",
                  title="Arquivos ja no stage antes da auditoria",
                  detail="%d arquivo(s): %s%s" % (
                      len(git_info["staged"]), ", ".join(git_info["staged"][:15]),
                      " ..." if len(git_info["staged"]) > 15 else ""),
                  recommendation="Confirmar com o usuario se esses arquivos fazem parte "
                                 "do conjunto aprovado. Nao commitar alteracoes nao "
                                 "relacionadas.")
    if git_info["modified"] and git_info["staged"]:
        audit.add(id="git-mixed-changes", severity=INFO, category="git",
                  title="Alteracoes misturadas (stage + working tree)",
                  detail="%d no stage, %d modificados fora do stage" % (
                      len(git_info["staged"]), len(git_info["modified"])),
                  recommendation="Separar mudancas de preparacao do repositorio de "
                                 "mudancas de funcionalidade.")

    names = {}
    for remote in git_info["remotes"]:
        names.setdefault(remote["name"], 0)
        names[remote["name"]] += 1
        if remote["has_credentials"]:
            audit.add(id="remote-credentials", severity=BLOCKER, category="remoto",
                      title="URL de remoto contem credencial",
                      detail="remote '%s': %s" % (remote["name"], remote["url_masked"]),
                      recommendation="Trocar por HTTPS sem credencial ou SSH e rotacionar "
                                     "o token exposto. Alteracao de remoto e comando "
                                     "separado, com aprovacao explicita.")
        if remote["insecure_http"]:
            audit.add(id="remote-insecure", severity=WARNING, category="remoto",
                      title="Remoto usa http:// sem TLS",
                      detail="remote '%s': %s" % (remote["name"], remote["url_masked"]),
                      recommendation="Usar https:// ou SSH.")
    if not git_info["remotes"]:
        audit.add(id="remote-absent", severity=INFO, category="remoto",
                  title="Nenhum remoto configurado",
                  recommendation="Confirmar owner, nome e visibilidade (privado por "
                                 "padrao) antes de criar o remoto (gate D).")

    for line in git_info["submodules"]:
        flag = line[:1]
        if flag == "-":
            audit.add(id="submodule-uninitialized", severity=WARNING, category="git",
                      title="Submodulo nao inicializado", detail=line.strip(),
                      recommendation="Inicializar com aprovacao ou documentar a "
                                     "dependencia.")
        elif flag in ("+", "U"):
            audit.add(id="submodule-dirty", severity=WARNING, category="git",
                      title="Submodulo com alteracoes ou conflito", detail=line.strip(),
                      recommendation="Resolver dentro do submodulo antes de commitar o "
                                     "ponteiro.")

    if git_info["lfs_attributes"] and not git_info["lfs_installed"]:
        audit.add(id="lfs-incomplete", severity=BLOCKER, category="tamanho",
                  title="Git LFS referenciado no .gitattributes, mas nao instalado",
                  recommendation="Instalar Git LFS (com aprovacao) antes de qualquer "
                                 "push, para nao publicar ponteiros quebrados.")

    if inv["nested_repos"]:
        audit.add(id="nested-repo", severity=WARNING, category="estrutura",
                  title="Repositorio Git aninhado",
                  detail="Diretorios com .git proprio: %s" % ", ".join(inv["nested_repos"][:10]),
                  recommendation="Decidir explicitamente: submodulo, remocao do .git "
                                 "interno ou exclusao do caminho. Nao decidir sozinho.")


def check_history_secrets(audit: Audit, git_info: dict):
    if not git_info.get("history_added_paths"):
        return
    hits = []
    for path in git_info["history_added_paths"]:
        name = os.path.basename(path)
        if matches_any(name, SECRET_FILE_EXEMPT):
            continue
        for pat, label in SECRET_FILE_PATTERNS:
            if fnmatch.fnmatch(name.lower(), pat.lower()):
                hits.append((path, label))
                break
    for path, label in hits[:50]:
        audit.add(id="history-secret-file", severity=BLOCKER, category="historico",
                  title="Arquivo sensivel presente no historico: %s" % label,
                  path=path,
                  detail="O caminho foi adicionado em algum commit alcancavel. Remover "
                         "o arquivo agora NAO remove o segredo do historico.",
                  recommendation="Tratar a credencial como comprometida: rotacionar/"
                                 "revogar. Limpeza de historico (filter-repo/BFG) somente "
                                 "em fluxo separado, com backup e aprovacao explicita. "
                                 "Nunca contornar push protection.")
    if git_info.get("history_truncated"):
        audit.add(id="history-truncated", severity=INFO, category="historico",
                  title="Historico verificado parcialmente",
                  detail="A lista de caminhos adicionados foi truncada.",
                  recommendation="Rodar um scanner dedicado (Gitleaks/TruffleHog) se "
                                 "houver suspeita.")


def check_gitignore(audit: Audit, root: str, git: "Git", git_info: dict, inv: dict):
    gi = os.path.join(root, ".gitignore")
    if not os.path.exists(gi):
        audit.add(id="gitignore-absent", severity=WARNING, category="gitignore",
                  title=".gitignore ausente",
                  recommendation="Propor .gitignore adaptado a stack, com diff completo, "
                                 "antes de qualquer stage.")
        return
    try:
        with open(gi, "r", encoding="utf-8", errors="replace") as fh:
            rules = [ln.rstrip("\n") for ln in fh]
    except OSError as exc:
        audit.add(id="gitignore-unreadable", severity=WARNING, category="gitignore",
                  title=".gitignore ilegivel", detail=str(exc))
        return

    broad = []
    for i, rule in enumerate(rules, start=1):
        r = rule.strip()
        if not r or r.startswith("#"):
            continue
        if r in ("*", "**", "/*", "*.*", ".", "/"):
            broad.append((i, r))
    if broad:
        audit.add(id="gitignore-broad", severity=WARNING, category="gitignore",
                  title="Regra ampla no .gitignore",
                  detail="; ".join("linha %d: '%s'" % (i, r) for i, r in broad),
                  path=".gitignore",
                  recommendation="Regras amplas podem esconder codigo-fonte legitimo. "
                                 "Restringir e validar com git check-ignore -v.")
    negations = [r.strip() for r in rules if r.strip().startswith("!")]
    if negations:
        audit.add(id="gitignore-negations", severity=INFO, category="gitignore",
                  title="Negacoes no .gitignore", path=".gitignore",
                  detail="%d regra(s) de negacao: %s" % (
                      len(negations), ", ".join(negations[:8])),
                  recommendation="Conferir precedencia: negacao nao reverte diretorio "
                                 "ja excluido. Validar com git check-ignore -v.")

    ignored_lock = []
    for lock in LOCKFILES:
        for rule in rules:
            r = rule.strip()
            if r and not r.startswith("#") and r.strip("/") == lock:
                ignored_lock.append(lock)
    if ignored_lock:
        audit.add(id="gitignore-lockfile", severity=WARNING, category="gitignore",
                  title="Lockfile ignorado", path=".gitignore",
                  detail="Ignorados: %s" % ", ".join(sorted(set(ignored_lock))),
                  recommendation="Na maioria dos ecossistemas de aplicacao o lockfile "
                                 "deve ser versionado. Confirmar a intencao.")

    # Explicar por que arquivos sensiveis estao (ou nao) ignorados.
    if git and git.available and git_info.get("is_repo"):
        candidates = [e["path"] for e in inv["files"]
                      if not matches_any(os.path.basename(e["path"]), SECRET_FILE_EXEMPT)
                      and any(fnmatch.fnmatch(os.path.basename(e["path"]).lower(), p.lower())
                              for p, _ in SECRET_FILE_PATTERNS)][:50]
        if candidates:
            explained = {}
            for start in range(0, len(candidates), 25):
                batch = candidates[start:start + 25]
                _ok, out, _err = git.run(
                    ["check-ignore", "-v", "--no-index", "--"] + batch)
                for line in (out or "").splitlines():
                    parts = line.rstrip("\r").split("\t")
                    if len(parts) >= 2:
                        explained[posix(parts[-1])] = parts[0]
            audit.ran("gitignore: check-ignore em arquivos sensiveis")
            for path in candidates:
                if path in explained:
                    audit.add(id="gitignore-covers", severity=INFO, category="gitignore",
                              title="Arquivo sensivel coberto por regra de ignore",
                              path=path, detail="regra: %s" % explained[path],
                              recommendation="Se o arquivo tambem estiver rastreado, "
                                             "ignorar NAO basta: propor git rm --cached.")
                else:
                    audit.add(id="gitignore-missing-rule", severity=WARNING,
                              category="gitignore",
                              title="Arquivo sensivel NAO coberto pelo .gitignore",
                              path=path,
                              recommendation="Propor regra especifica no .gitignore e "
                                             "revalidar com git check-ignore -v.")


def check_symlinks(audit: Audit, inv: dict):
    for link in inv["symlinks"]:
        if link["target_external"]:
            audit.add(id="symlink-external", severity=WARNING, category="estrutura",
                      title="Symlink apontando para fora da raiz", path=link["path"],
                      detail="Conteudo NAO foi lido nem inventariado.",
                      recommendation="Nao publicar conteudo externo. Confirmar a "
                                     "intencao do link com o usuario.")
    if inv["symlinks"]:
        audit.ran("estrutura: symlinks")


def check_unreadable(audit: Audit, inv: dict):
    for item in inv["unreadable"]:
        audit.add(id="unreadable", severity=INFO, category="ambiente",
                  title="Arquivo nao pode ser lido", path=item["path"],
                  detail=item["error"] or "erro de permissao",
                  recommendation="Verificar manualmente ou ajustar permissoes.")


def check_docs(audit: Audit, root: str, publish_set, stack: dict, git_info: dict):
    try:
        top = {n.lower() for n in os.listdir(root)}
    except OSError:
        return
    if not any(n.startswith("readme") for n in top):
        audit.add(id="doc-readme", severity=WARNING, category="documentacao",
                  title="README ausente",
                  recommendation="Propor README.md com objetivo, requisitos, instalacao, "
                                 "configuracao e uso. Nao inventar informacoes.")
    env_files = [p for p in publish_set if os.path.basename(p).lower() == ".env"] or \
                [p for p in publish_set if os.path.basename(p).lower().startswith(".env")]
    has_example = any(n.startswith(".env.") and
                      n.endswith((".example", ".sample", ".template")) for n in top)
    if env_files and not has_example:
        audit.add(id="doc-env-example", severity=INFO, category="documentacao",
                  title=".env.example ausente",
                  detail="O projeto usa variaveis de ambiente.",
                  recommendation="Propor .env.example apenas com placeholders seguros.")
    if not any(n == "license" or n.startswith("license.") or n.startswith("licence")
               for n in top):
        audit.add(id="doc-license", severity=INFO, category="documentacao",
                  title="LICENSE ausente",
                  detail="Ressalva, nao bloqueador. Repositorio privado nao exige licenca.",
                  recommendation="Nao criar LICENSE sem o usuario escolher a licenca "
                                 "conscientemente.")
    if not os.path.isdir(os.path.join(root, ".github", "workflows")):
        audit.add(id="doc-ci", severity=INFO, category="documentacao",
                  title="Sem workflow de CI",
                  detail="Ressalva. Comandos detectados: %s" % (
                      ", ".join(sorted(stack.get("commands", {}))) or "nenhum"),
                  recommendation="Propor CI apenas se houver comandos confiaveis e apos "
                                 "aprovacao.")
    if stack.get("monorepo"):
        audit.add(id="monorepo", severity=INFO, category="estrutura",
                  title="Monorepo/workspaces detectado",
                  detail="Workspaces: %s" % (", ".join(
                      str(w) for w in stack.get("workspaces") or []) or "ver manifesto"),
                  recommendation="Nao criar .gitignore conflitante na raiz sem analisar "
                                 "os pacotes; rodar verificacoes por pacote quando "
                                 "necessario.")


def check_gh(audit: Audit):
    gh = shutil.which("gh")
    if not gh:
        audit.skipped("github: gh CLI", "gh nao encontrado no PATH")
        audit.add(id="gh-missing", severity=INFO, category="github",
                  title="GitHub CLI (gh) nao encontrado",
                  detail="Configuracao do GitHub marcada como NAO VERIFICADA.",
                  recommendation="Usar git remote/HTTPS manualmente ou instalar o gh "
                                 "com aprovacao.")
        return
    audit.ran("github: presenca do gh CLI")
    audit.add(id="gh-present", severity=INFO, category="github",
              title="GitHub CLI disponivel",
              detail="Autenticacao NAO verificada por este script.",
              recommendation="Rodar 'gh auth status' (nunca --show-token) na fase de "
                             "verificacao do remoto.")


# ---------------------------------------------------------------------------
# Decisao e saida
# ---------------------------------------------------------------------------

def decide(findings):
    blockers = [f for f in findings if f.severity == BLOCKER]
    warnings = [f for f in findings if f.severity == WARNING]
    if blockers:
        return "BLOQUEADO PARA ENVIO", EXIT_BLOCKED
    if warnings:
        return "APTO PARA ENVIO", EXIT_WARN
    return "APTO PARA ENVIO", EXIT_READY


def build_report(audit: Audit, root: str, root_source: str, git_info: dict,
                 stack: dict, inv: dict, publish_set, args) -> dict:
    audit.findings.sort(key=lambda f: (SEV_ORDER.get(f.severity, 9), f.category,
                                       f.path, f.id))
    decision, code = decide(audit.findings)
    return {
        "tool": "audit_repository.py",
        "version": VERSION,
        "root": posix(root),
        "root_source": root_source,
        "git": git_info,
        "stack": stack,
        "inventory": {
            "files_analyzed": len(inv["files"]),
            "total_bytes": inv["total_bytes"],
            "truncated": inv["truncated"],
            "pruned_dirs": inv["pruned_dirs"][:200],
            "kept_ambiguous_dirs": inv["kept_ambiguous_dirs"][:50],
            "nested_repos": inv["nested_repos"],
            "symlinks": inv["symlinks"][:100],
            "unreadable": inv["unreadable"][:100],
        },
        "publish_set": {
            "count": len(publish_set),
            "sample": sorted(publish_set)[:200],
            "truncated": len(publish_set) > 200,
        },
        "findings": [asdict(f) for f in audit.findings],
        "counts": {
            "blockers": sum(1 for f in audit.findings if f.severity == BLOCKER),
            "warnings": sum(1 for f in audit.findings if f.severity == WARNING),
            "infos": sum(1 for f in audit.findings if f.severity == INFO),
        },
        "checks_run": audit.checks_run,
        "checks_skipped": audit.checks_skipped,
        "limits": {
            "max_scan_bytes": args.max_scan_bytes,
            "max_files": args.max_files,
            "history_commits": args.history_commits,
            "content_scan": not args.no_content_scan,
        },
        "disclaimer": ("Triagem previa. Nao substitui Gitleaks, TruffleHog ou o secret "
                       "scanning do GitHub."),
        "decision": decision,
        "exit_code": code,
    }


def render_markdown(report: dict) -> str:
    out = []
    a = out.append
    git = report["git"]
    counts = report["counts"]

    a("# Auditoria do repositorio")
    a("")
    a("## Decisao preliminar")
    a(report["decision"])
    a("")
    a("## Resumo")
    a("- Raiz analisada: `%s` (%s)" % (report["root"], report["root_source"]))
    langs = ", ".join(report["stack"]["languages"]) or "nao identificada"
    a("- Stack detectada: %s" % langs)
    if report["stack"]["manifests"]:
        a("- Manifestos: %s" % ", ".join(report["stack"]["manifests"]))
    if report["stack"]["lockfiles"]:
        a("- Lockfiles: %s" % ", ".join(report["stack"]["lockfiles"]))
    if report["stack"]["commands"]:
        a("- Comandos detectados: %s" % ", ".join(
            "%s=`%s`" % (k, v) for k, v in sorted(report["stack"]["commands"].items())))
    if not git["git_available"]:
        a("- Estado do Git: git nao disponivel no PATH (NAO VERIFICADO)")
    elif not git["is_repo"]:
        a("- Estado do Git: nao e repositorio Git")
    else:
        a("- Estado do Git: repositorio (%d rastreados, %d no stage, %d modificados, "
          "%d nao rastreados, %d em conflito)" % (
              len(git["tracked"]), len(git["staged"]), len(git["modified"]),
              len(git["untracked"]), len(git["unmerged"])))
        a("- Branch atual: %s%s" % (git["branch"] or "?",
                                    " (detached)" if git["detached"] else ""))
        a("- Upstream: %s" % (git["upstream"] or "nenhum"))
        if git["in_progress"]:
            a("- Operacao em andamento: %s" % ", ".join(git["in_progress"]))
    remotes = git.get("remotes") or []
    a("- Remoto: %s" % (", ".join("%s -> %s" % (r["name"], r["url_masked"])
                                  for r in remotes) or "nenhum"))
    a("- Quantidade de arquivos analisados: %d (%s)" % (
        report["inventory"]["files_analyzed"], human_size(report["inventory"]["total_bytes"])))
    a("- Quantidade de arquivos que seriam enviados: %d" % report["publish_set"]["count"])
    a("- Achados: %d bloqueador(es), %d alerta(s), %d informativo(s)" % (
        counts["blockers"], counts["warnings"], counts["infos"]))
    a("")

    def section(title, severity):
        items = [f for f in report["findings"] if f["severity"] == severity]
        a("## %s" % title)
        if not items:
            a("Nenhum.")
            a("")
            return
        for i, f in enumerate(items, start=1):
            loc = " (`%s`%s)" % (f["path"], ":%d" % f["line"] if f["line"] else "") \
                if f["path"] else ""
            a("%d. **%s**%s" % (i, f["title"], loc))
            if f["detail"]:
                a("   - %s" % f["detail"])
            if f["evidence"]:
                a("   - contexto (mascarado): `%s`" % f["evidence"])
            if f["recommendation"]:
                a("   - acao: %s" % f["recommendation"])
        a("")

    section("Bloqueadores", BLOCKER)
    section("Alertas e ressalvas", WARNING)
    section("Informacoes", INFO)

    a("## Arquivos que seriam incluidos")
    sample = report["publish_set"]["sample"]
    if not sample:
        a("Nenhum arquivo identificado.")
    else:
        for path in sample:
            a("- `%s`" % path)
        if report["publish_set"]["truncated"]:
            a("- ... (lista truncada em 200 itens)")
    a("")

    a("## Diretorios podados (nao inspecionados)")
    pruned = report["inventory"]["pruned_dirs"]
    if not pruned:
        a("Nenhum.")
    else:
        for item in pruned[:60]:
            a("- `%s` (%s)" % (item["path"], item["reason"]))
        if len(pruned) > 60:
            a("- ... (%d no total)" % len(pruned))
    if report["inventory"]["kept_ambiguous_dirs"]:
        a("")
        a("Diretorios de nome ambiguo mantidos no inventario (podem conter codigo "
          "legitimo): %s" % ", ".join("`%s`" % p for p in
                                      report["inventory"]["kept_ambiguous_dirs"]))
    a("")

    a("## Verificacoes executadas")
    for check in report["checks_run"]:
        a("- %s" % check)
    if not report["checks_run"]:
        a("- nenhuma")
    a("")
    a("## Verificacoes NAO executadas")
    if not report["checks_skipped"]:
        a("- nenhuma")
    for item in report["checks_skipped"]:
        a("- %s: %s" % (item["check"], item["reason"]))
    a("")
    a("> %s" % report["disclaimer"])
    if report["inventory"]["truncated"]:
        a("> Inventario truncado pelo limite --max-files.")
    a("")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def parse_args(argv):
    p = argparse.ArgumentParser(
        description="Auditoria somente leitura de um projeto antes de Git/GitHub.")
    p.add_argument("root", nargs="?", default=".", help="raiz do projeto")
    p.add_argument("--format", choices=("markdown", "json", "both"),
                   default="markdown")
    p.add_argument("--json", action="store_true",
                   help="atalho para --format json")
    p.add_argument("--exclude", action="append", default=[],
                   metavar="GLOB", help="exclusao adicional (pode repetir)")
    p.add_argument("--max-scan-bytes", type=int, default=DEFAULT_MAX_SCAN_BYTES)
    p.add_argument("--max-files", type=int, default=DEFAULT_MAX_FILES)
    p.add_argument("--history-commits", type=int, default=DEFAULT_HISTORY_COMMITS)
    p.add_argument("--no-content-scan", action="store_true")
    p.add_argument("--version", action="version", version=VERSION)
    return p.parse_args(argv)


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    args = parse_args(argv if argv is not None else sys.argv[1:])
    if args.json:
        args.format = "json"
    audit_history_limit[0] = max(1, args.history_commits)

    root = os.path.abspath(os.path.expanduser(args.root))
    if not os.path.isdir(root):
        sys.stderr.write("Raiz inexistente ou nao e diretorio: %s\n" % root)
        return EXIT_ERROR

    audit = Audit(root=posix(root))
    root_source = "argumento/cwd"

    git_info, git = collect_git(audit, root)

    if git_info.get("toplevel") and git_info["toplevel"] != posix(root):
        top = git_info["toplevel"]
        if posix(root).startswith(top.rstrip("/") + "/"):
            audit.add(id="root-subdir", severity=INFO, category="estrutura",
                      title="A raiz analisada e um subdiretorio do repositorio",
                      detail="toplevel do Git: %s | raiz analisada: %s" % (top, posix(root)),
                      recommendation="Confirmar com o usuario qual raiz deve ser "
                                     "auditada antes de propor qualquer alteracao.")
        root_source = "argumento/cwd (git toplevel: %s)" % top

    stack = detect_stack(root)
    audit.ran("stack: deteccao por manifestos")

    prune = build_prune_set(stack)
    inv = inventory(audit, root, prune, args.exclude, max(1, args.max_files))
    audit.ran("inventario: %d arquivos" % len(inv["files"]))

    tracked = set(git_info.get("tracked") or [])
    staged = set(git_info.get("staged") or [])
    ignored_entries = git_info.get("ignored_entries") or []
    ignored_dirs = tuple(e for e in ignored_entries if e.endswith("/"))
    ignored_files = set(e for e in ignored_entries if not e.endswith("/"))

    def is_ignored(rel: str) -> bool:
        if rel in ignored_files:
            return True
        return any(rel.startswith(d) for d in ignored_dirs)

    inventoried = {e["path"] for e in inv["files"]}
    if git_info.get("is_repo"):
        publish_set = set(tracked) | set(staged) | {
            p for p in inventoried if not is_ignored(p)}
        publish_set = {p for p in publish_set if p in inventoried or p in tracked}
    else:
        publish_set = set(inventoried)
        if os.path.exists(os.path.join(root, ".gitignore")) and not git_info["git_available"]:
            audit.skipped("gitignore efetivo",
                          "sem git no PATH nao e possivel avaliar as regras")

    classify_files(audit, inv, git_info, publish_set, tracked, staged, ignored_dirs)
    audit.ran("classificacao: arquivos sensiveis, artefatos e tamanho")

    if not args.no_content_scan:
        scan_content(audit, root, inv["files"], publish_set, tracked, staged,
                     max(1024, args.max_scan_bytes))
    else:
        audit.skipped("conteudo: varredura de segredos", "--no-content-scan")

    check_case_collisions(audit, inv)
    check_line_endings(audit, root, inv,
                       os.path.exists(os.path.join(root, ".gitattributes")))
    check_symlinks(audit, inv)
    check_unreadable(audit, inv)
    check_git_state(audit, git_info, inv)
    check_history_secrets(audit, git_info)
    if git_info.get("is_repo"):
        check_gitignore(audit, root, git, git_info, inv)
    elif os.path.exists(os.path.join(root, ".gitignore")):
        check_gitignore(audit, root, None, git_info, inv)
    else:
        audit.add(id="gitignore-absent", severity=WARNING, category="gitignore",
                  title=".gitignore ausente",
                  recommendation="Propor .gitignore adaptado a stack, com diff completo, "
                                 "antes de qualquer stage.")
    check_docs(audit, root, publish_set, stack, git_info)
    check_gh(audit)

    report = build_report(audit, root, root_source, git_info, stack, inv,
                          publish_set, args)

    if args.format in ("markdown", "both"):
        sys.stdout.write(render_markdown(report))
    if args.format == "both":
        sys.stdout.write("\n<!-- JSON -->\n")
    if args.format in ("json", "both"):
        sys.stdout.write(json.dumps(report, indent=2, ensure_ascii=False) + "\n")

    return report["exit_code"]


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(EXIT_ERROR)
    except Exception as exc:  # nunca deixa a auditoria "passar" por erro interno
        sys.stderr.write("Erro interno na auditoria: %r\n" % (exc,))
        sys.exit(EXIT_ERROR)
