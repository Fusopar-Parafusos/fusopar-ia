"""Testes de check_workflow.py (precisam de PyYAML; pulam sem ele)."""
import sys
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import check_workflow as cw  # noqa: E402

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

SHA = "0" * 40

BOM = textwrap.dedent(f"""
    name: Deploy
    on:
      workflow_run:
        workflows: [CI]
        types: [completed]
        branches: [main]
      workflow_dispatch:
        inputs:
          motivo: {{type: string}}
    permissions:
      contents: read
    concurrency:
      group: deploy-app
      cancel-in-progress: false
    jobs:
      deploy:
        runs-on: [self-hosted, app-prod]
        timeout-minutes: 30
        steps:
          - uses: actions/checkout@{SHA}
          - name: pedir
            env:
              MOTIVO: ${{{{ inputs.motivo }}}}
            run: echo "$MOTIVO"
""")

RUIM = textwrap.dedent("""
    on:
      pull_request:
      push:
      schedule:
        - cron: "0 12 * * 1-5"
    jobs:
      deploy:
        runs-on: [self-hosted, app-prod]
        steps:
          - uses: actions/checkout@v4
          - run: echo "${{ github.event.head_commit.message }}"
          - run: echo ${{ secrets.TOKEN }}
""")


@unittest.skipIf(yaml is None, "PyYAML ausente")
class Regras(unittest.TestCase):
    def regras(self, texto):
        return {(f["rule"], f["severity"]) for f in cw.check("x.yml", yaml.safe_load(texto))}

    def test_workflow_bom_sem_achado(self):
        self.assertEqual(self.regras(BOM), set())

    def test_workflow_ruim_acha_tudo(self):
        self.assertEqual(self.regras(RUIM), {
            ("W001", "HIGH"), ("W002", "HIGH"), ("W004", "BLOCKER"), ("W005", "HIGH"),
            ("W006", "MEDIUM"), ("W007", "LOW"), ("W008", "INFO"), ("W009", "MEDIUM"),
            ("W010", "MEDIUM")})

    def test_on_como_lista_e_string(self):
        self.assertIn(("W004", "BLOCKER"), self.regras(
            "on: [push, pull_request]\npermissions: {}\n"
            "jobs: {a: {runs-on: self-hosted, timeout-minutes: 5, steps: []}}"))
        self.assertIn(("W003", "HIGH"), self.regras(
            "on: pull_request_target\npermissions: {}\njobs: {}"))

    def test_push_so_na_main_nao_e_w005(self):
        self.assertNotIn(("W005", "HIGH"), self.regras(
            "on: {push: {branches: [main]}}\npermissions: {}\nconcurrency: x\n"
            "jobs: {a: {runs-on: [self-hosted, l], timeout-minutes: 5, steps: []}}"))


if __name__ == "__main__":
    unittest.main()
