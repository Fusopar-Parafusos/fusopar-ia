"""Testes de deploy_window.py.  python -m unittest discover -s scripts/tests"""
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "deploy_window.py"
sys.path.insert(0, str(SCRIPT.parent))
import deploy_window as dw  # noqa: E402


def at(s):
    return datetime.fromisoformat(s)


class Bordas(unittest.TestCase):
    def test_casos_de_borda(self):
        for now, needs, expected in dw.CASES:
            with self.subTest(now=now, needs=needs):
                self.assertEqual(dw.evaluate(at(now), needs).allowed, expected)

    def test_proxima_janela(self):
        self.assertEqual(dw.evaluate(at("2026-10-26T10:00")).next_window_start,
                         at("2026-10-26T12:30"))
        self.assertEqual(dw.evaluate(at("2026-10-30T13:10")).next_window_start,
                         at("2026-10-30T17:30"))
        # sábado à tarde: só segunda no almoço (domingo à noite não abre)
        self.assertEqual(dw.evaluate(at("2026-10-31T12:00")).next_window_start,
                         at("2026-11-02T12:30"))

    def test_dentro_mas_sem_tempo_aponta_a_seguinte(self):
        d = dw.evaluate(at("2026-10-26T12:58"), 3)
        self.assertFalse(d.allowed)
        self.assertEqual(d.window_end, at("2026-10-26T13:00"))
        self.assertEqual(d.next_window_start, at("2026-10-26T17:30"))

    def test_feriado_em_dia_util_libera_o_dia_todo(self):
        h = frozenset({date(2026, 10, 28)})   # quarta
        self.assertTrue(dw.evaluate(at("2026-10-28T09:00"), 0, h).allowed)
        self.assertTrue(dw.evaluate(at("2026-10-28T15:00"), 0, h).allowed)
        # emenda com a noite de terça e a de quarta: uma janela só
        d = dw.evaluate(at("2026-10-27T23:58"), 0, h)
        self.assertEqual((d.window_start, d.window_end),
                         (at("2026-10-27T17:30"), at("2026-10-29T07:30")))
        self.assertTrue(dw.evaluate(at("2026-10-28T23:58"), 10, h).allowed)
        self.assertFalse(dw.evaluate(at("2026-10-29T09:00"), 0, h).allowed)

    def test_feriado_na_segunda_abre_desde_a_meia_noite(self):
        h = frozenset({date(2026, 11, 2)})
        self.assertFalse(dw.evaluate(at("2026-11-01T23:59"), 0, h).allowed)
        self.assertTrue(dw.evaluate(at("2026-11-02T00:00"), 0, h).allowed)
        self.assertEqual(dw.evaluate(at("2026-10-31T12:00"), 0, h).next_window_start,
                         at("2026-11-02T00:00"))

    def test_argumentos_invalidos(self):
        with self.assertRaises(ValueError):
            dw.evaluate(at("2026-10-26T12:40"), -1)
        with self.assertRaises(ValueError):
            dw.evaluate(at("2026-10-26T12:40+00:00"))


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args],
                              capture_output=True, text=True, encoding="utf-8")

    def test_codigos_de_saida(self):
        self.assertEqual(self.run_cli("--now", "2026-10-26T12:40").returncode, 0)
        self.assertEqual(self.run_cli("--now", "2026-10-26T12:00").returncode, 10)
        self.assertEqual(self.run_cli("--now", "não-é-data").returncode, 2)

    def test_json(self):
        r = self.run_cli("--now", "2026-10-26T12:58", "--needs-minutes", "3", "--json")
        out = json.loads(r.stdout)
        self.assertEqual(r.returncode, 10)
        self.assertEqual(out["state"], "WAITING_WINDOW")
        self.assertEqual(out["next_window_start"], "2026-10-26T17:30")

    def test_arquivo_de_feriados(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False,
                                         encoding="utf-8") as fh:
            fh.write("# Finados\n2026-11-02\n")
        try:
            r = self.run_cli("--now", "2026-11-02T10:00", "--holidays", fh.name)
            self.assertEqual(r.returncode, 0)
            r = self.run_cli("--now", "2026-11-02T10:00", "--holidays", fh.name + ".x")
            self.assertEqual(r.returncode, 2)   # arquivo ausente fecha a janela
        finally:
            Path(fh.name).unlink()

    def test_self_test(self):
        r = self.run_cli("--self-test")
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == "__main__":
    unittest.main()
