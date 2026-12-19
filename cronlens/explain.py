"""Human-readable explanations of cron expressions, in English or Portuguese."""

from __future__ import annotations

from .parser import CronExpression

MONTH_EN = ["", "January", "February", "March", "April", "May", "June", "July",
            "August", "September", "October", "November", "December"]
MONTH_PT = ["", "janeiro", "fevereiro", "março", "abril", "maio", "junho",
            "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
DOW_EN = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
DOW_PT = ["domingo", "segunda-feira", "terça-feira", "quarta-feira",
          "quinta-feira", "sexta-feira", "sábado"]


def _fmt_values(values: frozenset, lo: int, hi: int, names=None) -> str:
    ordered = sorted(values)
    if len(ordered) == hi - lo + 1:
        return "*"
    def label(v):
        return names[v] if names else str(v)
    # collapse consecutive runs into a-b
    parts, start, prev = [], ordered[0], ordered[0]
    for v in ordered[1:]:
        if v == prev + 1:
            prev = v
            continue
        parts.append(label(start) if start == prev else f"{label(start)}-{label(prev)}")
        start = prev = v
    parts.append(label(start) if start == prev else f"{label(start)}-{label(prev)}")
    return ",".join(parts)


def explain(expr: CronExpression, lang: str = "en") -> str:
    """One-sentence explanation of *expr*. lang is 'en' or 'pt'."""
    if lang not in ("en", "pt"):
        raise ValueError("lang must be 'en' or 'pt'")
    pt = lang == "pt"
    if expr.reboot:
        return ("Runs once at cron daemon startup (@reboot)."
                if not pt else
                "Executa uma vez na inicialização do daemon cron (@reboot).")
    minutes = _fmt_values(expr.minutes, 0, 59)
    hours = _fmt_values(expr.hours, 0, 23)
    dom = _fmt_values(expr.days_of_month, 1, 31)
    months = _fmt_values(expr.months, 1, 12, MONTH_PT if pt else MONTH_EN)
    dow = _fmt_values(expr.days_of_week, 0, 6, DOW_PT if pt else DOW_EN)

    if minutes == "*" and hours == "*":
        time_part = "every minute" if not pt else "a cada minuto"
    elif minutes == "*":
        time_part = (f"every minute of hour(s) {hours}" if not pt
                     else f"a cada minuto da(s) hora(s) {hours}")
    elif hours == "*":
        time_part = (f"at minute(s) {minutes} of every hour" if not pt
                     else f"no(s) minuto(s) {minutes} de cada hora")
    else:
        time_part = (f"at {hours}:{minutes.zfill(2) if minutes.isdigit() else minutes}"
                     if not pt else
                     f"às {hours}:{minutes.zfill(2) if minutes.isdigit() else minutes}")
        if "," in minutes or "-" in minutes or "," in hours or "-" in hours:
            time_part = (f"at minute(s) {minutes}, hour(s) {hours}" if not pt
                         else f"no(s) minuto(s) {minutes}, hora(s) {hours}")

    clauses = [time_part]
    if dom != "*":
        clauses.append(f"on day-of-month {dom}" if not pt else f"no(s) dia(s) do mês {dom}")
    if months != "*":
        clauses.append(f"in {months}" if not pt else f"em {months}")
    if dow != "*":
        clauses.append(f"on {dow}" if not pt else f"em {dow}")
    if expr.dom_restricted and expr.dow_restricted:
        clauses.append("(day-of-month OR day-of-week — classic cron semantics)"
                       if not pt else
                       "(dia do mês OU dia da semana — semântica clássica do cron)")
    sentence = ", ".join(clauses)
    return sentence[0].upper() + sentence[1:] + "."
