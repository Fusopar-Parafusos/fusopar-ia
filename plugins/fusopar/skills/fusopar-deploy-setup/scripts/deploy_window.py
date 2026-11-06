#!/usr/bin/env python3
"""Decide se uma troca de versão cabe na janela de deploy Fusopar.

Janela padrão (America/Sao_Paulo), início inclusivo e fim exclusivo:
    seg-sex 12:30 -> 13:00
    seg-sex 17:30 -> 07:30 do dia seguinte  (sexta 17:30 -> sábado 07:30)
    feriado listado em --holidays: o dia inteiro (fora do horário comercial)
Fora disso, bloqueado: sábado após 07:30, domingo e segunda antes de 07:30.

A pergunta não é "o job começou na janela?", e sim "a troca, mais o
healthcheck e um eventual rollback, terminam antes de a janela fechar?".
Por isso --needs-minutes: o intervalo [agora, agora + N) inteiro precisa
caber numa janela. Chame no ponto de não retorno, imediatamente antes de
trocar a versão. Janelas que se encostam (feriado + noite) contam como uma.

Saída: 0 = pode publicar, 10 = fora da janela (WAITING_WINDOW),
2 = não foi possível decidir (fuso, argumento, arquivo): trate como bloqueado.

Uso:
    deploy_window.py [--needs-minutes N] [--holidays ARQ] [--now ISO] [--json]
    deploy_window.py --self-test

--now aceita hora local de São Paulo sem fuso ("2026-10-30T17:45") ou com
fuso ("2026-10-30T20:45+00:00", exige a base de fusos). --holidays: um
YYYY-MM-DD por linha (# comenta).

Sem dependências fora da biblioteca padrão. No Windows, ZoneInfo precisa do
pacote tzdata; sem ele, sem --now, o script sai 2 (fecha, não abre).
"""
import argparse
import json
import sys
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

TZ_NAME = "America/Sao_Paulo"
# (hora início, hora fim, fim no dia seguinte?) para cada dia de seg (0) a sex (4).
WINDOWS = ((time(12, 30), time(13, 0), False), (time(17, 30), time(7, 30), True))
WEEKDAYS_THAT_OPEN = range(0, 5)
MAX_NEEDS_MINUTES = 600
LOOKAHEAD_DAYS = 15


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    window_start: datetime | None
    window_end: datetime | None
    next_window_start: datetime | None


def _windows_starting(day, holidays):
    if day in holidays:
        yield datetime.combine(day, time()), datetime.combine(day + timedelta(days=1), time())
    if day.weekday() not in WEEKDAYS_THAT_OPEN:
        return
    for start_t, end_t, next_day in WINDOWS:
        start = datetime.combine(day, start_t)
        end = datetime.combine(day + timedelta(days=1 if next_day else 0), end_t)
        yield start, end


def _merged(windows):
    out = []
    for start, end in sorted(windows):
        if out and start <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return out


def evaluate(now, needs_minutes=0, holidays=frozenset()):
    """now: datetime ingênuo, já no horário local de São Paulo."""
    if now.tzinfo is not None:
        raise ValueError("evaluate() recebe hora local sem fuso")
    if not 0 <= needs_minutes <= MAX_NEEDS_MINUTES:
        raise ValueError(f"needs_minutes fora de 0..{MAX_NEEDS_MINUTES}")
    need = timedelta(minutes=needs_minutes)
    windows = _merged(w for offset in range(-1, LOOKAHEAD_DAYS)
                      for w in _windows_starting(now.date() + timedelta(days=offset), holidays))

    nxt = next((s for s, _ in windows if s > now), None)
    for start, end in windows:
        if start <= now < end:
            if now + need <= end:
                return Decision(True, "dentro da janela", start, end, nxt)
            return Decision(False, f"janela fecha às {end:%H:%M}; a troca precisa de "
                                   f"{needs_minutes} min", start, end, nxt)
    return Decision(False, "fora da janela", None, None, nxt)


def _now_local(now_arg):
    if now_arg:
        dt = datetime.fromisoformat(now_arg)
        if dt.tzinfo is None:
            return dt
    else:
        dt = None
    from zoneinfo import ZoneInfo  # import tardio: --now local não precisa da base
    tz = ZoneInfo(TZ_NAME)
    dt = dt.astimezone(tz) if dt else datetime.now(tz)
    return dt.replace(tzinfo=None)


def _read_dates(path):
    dates = set()
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.split("#", 1)[0].strip()
            if line:
                dates.add(date.fromisoformat(line))
    return frozenset(dates)


def _iso(dt):
    return dt.isoformat(timespec="minutes") if dt else None


# Casos de borda: (agora local, needs_minutes, permitido?)
# 2026-10-26 é segunda-feira; 2026-10-31 sábado; 2026-11-01 domingo.
CASES = (
    ("2026-10-26T11:50", 0, False), ("2026-10-26T12:29", 0, False),
    ("2026-10-26T12:30", 0, True), ("2026-10-26T12:59", 0, True),
    ("2026-10-26T13:00", 0, False), ("2026-10-26T12:56", 4, True),
    ("2026-10-26T12:57", 4, False),
    ("2026-10-26T17:29", 0, False), ("2026-10-26T17:30", 0, True),
    ("2026-10-26T23:58", 5, True), ("2026-10-27T00:00", 0, True),
    ("2026-10-27T07:27", 3, True), ("2026-10-27T07:28", 3, False),
    ("2026-10-27T07:29", 0, True), ("2026-10-27T07:30", 0, False),
    ("2026-10-26T00:30", 0, False), ("2026-10-26T07:00", 0, False),
    ("2026-10-30T17:30", 0, True), ("2026-10-31T03:00", 0, True),
    ("2026-10-31T07:30", 0, False), ("2026-10-31T12:00", 0, False),
    ("2026-11-01T20:00", 0, False), ("2026-10-28T10:00", 0, False),
)


def self_test():
    failures = 0
    for now, needs, expected in CASES:
        got = evaluate(datetime.fromisoformat(now), needs).allowed
        mark = "ok " if got == expected else "ERR"
        failures += got != expected
        print(f"{mark} {now} +{needs:>2}min -> {'pode' if got else 'bloqueado'}")
    print(f"{len(CASES) - failures}/{len(CASES)} casos")
    return 0 if failures == 0 else 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--needs-minutes", type=int, default=0)
    p.add_argument("--holidays")
    p.add_argument("--now")
    p.add_argument("--json", action="store_true")
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args(argv)
    # Quem lê a saída (executor, PowerShell) espera UTF-8; o console do Windows usa cp1252.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    if a.self_test:
        return self_test()
    try:
        holidays = _read_dates(a.holidays) if a.holidays else frozenset()
        d = evaluate(_now_local(a.now), a.needs_minutes, holidays)
    except Exception as exc:  # qualquer dúvida fecha a janela
        print(f"deploy_window: não foi possível decidir ({exc}); tratando como bloqueado",
              file=sys.stderr)
        return 2
    out = {"allowed": d.allowed, "state": "ALLOWED" if d.allowed else "WAITING_WINDOW",
           "reason": d.reason, "window_start": _iso(d.window_start),
           "window_end": _iso(d.window_end), "next_window_start": _iso(d.next_window_start),
           "timezone": TZ_NAME}
    if a.json:
        print(json.dumps(out, ensure_ascii=False))
    else:
        print(f"{out['state']}: {d.reason}; próxima janela: {out['next_window_start']}")
    return 0 if d.allowed else 10


if __name__ == "__main__":
    sys.exit(main())
