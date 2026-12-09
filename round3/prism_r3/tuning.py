"""One selection rule and one grid-expansion rule for every family (R2-Maj-17).

Selection, per trace, family and deadline, on the validation week only: the cheapest setting whose violating-window rate
is at most the target; if none qualifies, the least violating one. Ties: lower rate (or cost), then the smaller memory
size, then the more conservative parameter (the family's `conservative` order).
Each memory size is tuned on its own: its grid is run and the rule applied to that size. If the selected parameter is the
smallest or largest value run, the next value of the family's ladder on that side is run and the rule applied again, until
the selection is interior or the ladder ends at the family's hard limit. The rule then picks among all settings of all
sizes. A selection that still sits on a hard limit is reported as such.
A size is skipped when it cannot hold the selection (engine.World.bounds): even with every record warm it exceeds the
target, or its executions alone cost at least as much as a compliant setting already found. If nothing compliant is found,
skipped sizes that could still be less violating are run after all. Sizes are searched independently of each other, so
skipping saves runs and changes no selection (tests/test_tuning.py)."""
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


def tune(family, fam, mems, target, evaluate, bounds=None):
    """fam: dict(grid, down, up, conservative). evaluate(mem, param) -> dict(cost, viol, ...). bounds(mem) -> dict(cost, viol):
    values no setting at that size can beat. Returns the selection record."""
    rows, added, skipped, B = {}, [], {}, {}

    def run(mem, p):
        if (mem, p) not in rows:
            rows[(mem, p)] = dict(mem=mem, param=p, **evaluate(mem, p))

    def best():
        return select(list(rows.values()), target, fam["conservative"]) if rows else None

    def search(mem):
        for p in fam["grid"]:
            run(mem, p)
        while True:
            mine = [r for r in rows.values() if r["mem"] == mem]
            v = next_value([r["param"] for r in mine], select(mine, target, fam["conservative"])["param"], fam["down"], fam["up"])
            if v is None:
                return
            added.append(dict(mem=mem, param=v))
            run(mem, v)

    for m in sorted(mems, key=lambda q: q or 0):
        s = best()
        if bounds is not None:
            B[m] = bounds(m)
            if B[m]["viol"] > target + TOL:
                skipped[m] = "violates the target even if every record is warm"
                continue
            if s is not None and s["viol"] <= target + TOL and B[m]["cost"] >= s["cost"]:
                skipped[m] = "executions alone cost at least as much as the compliant setting found"
                continue
        search(m)
    s = best()
    while s is None or s["viol"] > target + TOL:               # nothing compliant: could a skipped size violate no more?
        rest = [m for m in skipped if s is None or B[m]["viol"] <= s["viol"]]
        if not rest:
            break
        m = min(rest, key=lambda q: (B[q]["viol"], q))
        del skipped[m]
        search(m)
        s = best()
    ran = [p for (m, p) in rows if m == s["mem"]]
    return dict(family=family, mem=s["mem"], param=s["param"], compliant=bool(s["viol"] <= target + TOL), val_cost=s["cost"],
                val_viol=s["viol"], expansions=added, at_hard_limit=bool(s["param"] in (min(ran), max(ran))),
                skipped_sizes={str(k): v for k, v in skipped.items()}, size_bounds={str(k): v for k, v in B.items()},
                grid_rows=sorted(rows.values(), key=lambda r: (r["mem"] or 0, r["param"])))
