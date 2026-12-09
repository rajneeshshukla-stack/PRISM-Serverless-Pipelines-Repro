"""One selection rule and one grid-expansion rule for every family (R2-Maj-17).

Selection, per trace, family and deadline, on the validation week only: the cheapest setting whose violating-window rate
is at most the target; if none qualifies, the least violating one. Ties: lower rate (or cost), then the smaller memory
size, then the more conservative parameter (the family's `conservative` order).
Expansion: if the selected parameter is the smallest or largest value run at its memory size, the next value of the
family's ladder on that side is run and the selection is repeated, until the selection is interior or the ladder ends at
the family's hard limit. A selection that still sits on a hard limit is reported as such."""
from __future__ import annotations

TOL = 1e-12


def select(rows, target, conservative):
    """rows: dicts with mem, param, cost, viol. conservative: 'low' or 'high' parameter values provision more."""
    sign = 1.0 if conservative == "low" else -1.0
    tie = lambda r: (r["mem"] or 0, sign * r["param"])  # noqa: E731
    ok = [r for r in rows if r["viol"] <= target + TOL]
    if ok:
        return min(ok, key=lambda r: (r["cost"], r["viol"], *tie(r)))
    return min(rows, key=lambda r: (r["viol"], r["cost"], *tie(r)))


def next_value(ran, selected, down, up):
    """The ladder value to add, or None when the selection is interior or at a hard limit."""
    lo, hi = min(ran), max(ran)
    if selected == lo:
        more = [v for v in down if v < lo - TOL]
        if more:
            return max(more)
    if selected == hi:
        more = [v for v in up if v > hi + TOL]
        if more:
            return min(more)
    return None


def tune(family, fam, mems, target, evaluate):
    """fam: dict(grid, down, up, conservative). evaluate(mem, param) -> dict(cost, viol). Returns the selection record."""
    rows = {}

    def run(mem, p):
        if (mem, p) not in rows:
            rows[(mem, p)] = dict(mem=mem, param=p, **evaluate(mem, p))

    for m in mems:
        for p in fam["grid"]:
            run(m, p)
    added = []
    while True:
        s = select(list(rows.values()), target, fam["conservative"])
        ran = [p for (m, p) in rows if m == s["mem"]]
        v = next_value(ran, s["param"], fam["down"], fam["up"])
        if v is None:
            break
        added.append(dict(mem=s["mem"], param=v))
        run(s["mem"], v)
    at_limit = s["param"] in (min(ran), max(ran))
    return dict(family=family, mem=s["mem"], param=s["param"], compliant=bool(s["viol"] <= target + TOL), val_cost=s["cost"],
                val_viol=s["viol"], expansions=added, at_hard_limit=bool(at_limit), grid_rows=sorted(
                    rows.values(), key=lambda r: (r["mem"] or 0, r["param"])))
