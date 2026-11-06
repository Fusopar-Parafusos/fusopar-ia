#!/usr/bin/env python3
"""Linter de segurança para workflows do GitHub Actions (somente leitura).

    python check_workflow.py <arquivo.yml | pasta .github/workflows> [--json]

Regras:
  W001 HIGH     sem `permissions:` no topo (GITHUB_TOKEN herda o padrão do repositório)
  W002 HIGH     expressão não confiável (`github.event.*`, `head_ref`, `inputs.*`)
                dentro de `run:` — injeção de shell; passe por `env:`
  W003 HIGH     gatilho `pull_request_target`
  W004 BLOCKER  job self-hosted num workflow disparado por PR, comentário ou fork
  W005 HIGH     job self-hosted com `push` sem filtro de branches (qualquer branch roda)
  W006 MEDIUM   job self-hosted sem `concurrency` (no job ou no workflow)
  W007 LOW      job sem `timeout-minutes`
  W008 INFO     `schedule` em workflow com job self-hosted: não dispara no horário
  W009 MEDIUM   `uses:` de terceiro sem SHA de 40 caracteres
  W010 MEDIUM   `secrets.*` em workflow disparado por pull_request

O que NÃO cobre: workflows de OUTRAS branches pedindo o label do runner,
configuração do repositório (rulesets, environments), conteúdo de scripts
chamados pelo `run:`. Ver references/runner-security.md.

Saída: 0 sem BLOCKER/HIGH, 1 com BLOCKER/HIGH, 2 erro (ex.: PyYAML ausente).
"""
import json
import re
import sys
from pathlib import Path

UNTRUSTED = re.compile(
    r"\$\{\{[^}]*\b(github\.event\.|github\.head_ref|inputs\.)[^}]*\}\}")
PR_TRIGGERS = {"pull_request", "pull_request_target", "issue_comment",
               "pull_request_review", "pull_request_review_comment", "discussion_comment"}
SHA_REF = re.compile(r"@[0-9a-f]{40}$")
SEVERITY_ORDER = ["BLOCKER", "HIGH", "MEDIUM", "LOW", "INFO"]


def _triggers(doc):
    # PyYAML (YAML 1.1) lê a chave `on` como o booleano True.
    on = doc.get("on", doc.get(True))
    if isinstance(on, str):
        return {on: None}
    if isinstance(on, list):
        return {t: None for t in on}
    return on or {}


def _is_self_hosted(runs_on):
    if isinstance(runs_on, str):
        return runs_on == "self-hosted"
    if isinstance(runs_on, list):
        return "self-hosted" in runs_on
    if isinstance(runs_on, dict):  # {group:, labels:}
        return _is_self_hosted(runs_on.get("labels")) or "group" in runs_on
    return False


def _iter_steps(job):
    for i, step in enumerate(job.get("steps") or []):
        if isinstance(step, dict):
            yield i, step


def check(path, doc):
    findings = []

    def add(rule, sev, where, msg):
        findings.append({"file": str(path), "rule": rule, "severity": sev,
                         "where": where, "message": msg})

    if not isinstance(doc, dict):
        add("W000", "HIGH", "-", "arquivo não é um workflow válido")
        return findings
    trig = _triggers(doc)
    jobs = doc.get("jobs") or {}
    any_self_hosted = False

    if "permissions" not in doc:
        add("W001", "HIGH", "topo", "declare `permissions:` mínimo (ex.: contents: read)")
    if "pull_request_target" in trig:
        add("W003", "HIGH", "on", "pull_request_target roda com segredos no contexto da base")

    for name, job in jobs.items():
        if not isinstance(job, dict):
            continue
        sh = _is_self_hosted(job.get("runs-on"))
        any_self_hosted |= sh
        if sh:
            bad = sorted(PR_TRIGGERS & set(trig))
            if bad:
                add("W004", "BLOCKER", f"jobs.{name}",
                    f"runner self-hosted em workflow disparado por {', '.join(bad)}")
            push = trig.get("push", "absent")
            if push is None or (isinstance(push, dict) and not push.get("branches")):
                add("W005", "HIGH", f"jobs.{name}",
                    "push sem `branches:` — qualquer branch executa no runner")
            if "concurrency" not in job and "concurrency" not in doc:
                add("W006", "MEDIUM", f"jobs.{name}", "deploy sem `concurrency`")
        if "timeout-minutes" not in job and "uses" not in job:
            add("W007", "LOW", f"jobs.{name}", "sem `timeout-minutes`")
        for i, step in _iter_steps(job):
            where = f"jobs.{name}.steps[{i}]" + (f" ({step['name']})" if "name" in step else "")
            run = step.get("run")
            if isinstance(run, str) and UNTRUSTED.search(run):
                add("W002", "HIGH", where, "expressão não confiável dentro de `run:`; use `env:`")
            uses = step.get("uses")
            if isinstance(uses, str) and not uses.startswith(("./", "docker://")) \
                    and not SHA_REF.search(uses):
                add("W009", "MEDIUM", where, f"`{uses}` não está fixado por SHA")
        if "pull_request" in trig and "secrets." in json.dumps(job, default=str):
            add("W010", "MEDIUM", f"jobs.{name}", "segredo usado em job de pull_request")

    if any_self_hosted and "schedule" in trig:
        add("W008", "INFO", "on.schedule",
            "schedule do GitHub atrasa (horas); não use para horário operacional")
    return findings


def main(argv):
    args = [a for a in argv[1:] if a != "--json"]
    as_json = "--json" in argv
    if len(args) != 1:
        print(__doc__)
        return 2
    try:
        import yaml
    except ImportError:
        print("check_workflow: PyYAML não instalado (pip install pyyaml) — NOT_VERIFIED",
              file=sys.stderr)
        return 2
    target = Path(args[0])
    files = sorted(target.glob("*.y*ml")) if target.is_dir() else [target]
    if not files:
        print(f"check_workflow: nenhum workflow em {target}", file=sys.stderr)
        return 2
    findings = []
    for f in files:
        try:
            doc = yaml.safe_load(f.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            print(f"check_workflow: {f}: {exc}", file=sys.stderr)
            return 2
        findings.extend(check(f, doc))
    findings.sort(key=lambda x: (SEVERITY_ORDER.index(x["severity"]), x["file"], x["rule"]))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if as_json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        for x in findings:
            print(f"{x['severity']:<8} {x['rule']} {x['file']} {x['where']}: {x['message']}")
        print(f"{len(files)} arquivo(s), {len(findings)} achado(s)")
    return 1 if any(x["severity"] in ("BLOCKER", "HIGH") for x in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
