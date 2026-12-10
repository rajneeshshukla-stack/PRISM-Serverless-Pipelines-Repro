#!/usr/bin/env python3
"""Configuration dependence (round3/protocol/reading_rules_cycle3.md: R3-T21A rule (4), R3-T19A rule (5)): the same paired comparison under
Configuration A and Configuration B, side by side, read for each quantity as
  "the same reading under both configurations" if both 95% intervals include 0, or both exclude it with the same sign;
  "the reading depends on the configuration" otherwise.
  python configuration_dependence.py <table A.csv> <table B.csv> --select=<col>=<value>[;<col>=<value>...] --by=<col>[,<col>...] [--quantities=cost,viol]
Rows are matched on the --by columns after --select keeps the comparison asked for (for example --select="base=PRISM;comparator=QuantProv-q90"
--by=deadline_s; "scenario=irregular|after_15" accepts either value). A quantity q is read from the columns q_lo and q_hi, with its estimate in cost_pct or viol_points. The tables are used as written
(each is verified separately). Development evidence: no decision is drawn."""
import csv
import sys

EST = {"cost": "cost_pct", "viol": "viol_points"}


def side(lo, hi):
    return "includes 0" if lo <= 0 <= hi else ("below 0" if hi < 0 else "above 0")


def load(path, select, by):
    rows = list(csv.DictReader(open(path, newline="", encoding="utf-8")))
    keep = [r for r in rows if all(r[c] in v.split("|") for c, v in select)]   # "a|b" accepts either value
    out = {}
    for r in keep:
        k = tuple(f"{float(r[c]):g}" if c.endswith("_s") else r[c] for c in by)
        assert k not in out, (path, k)
        out[k] = r
    return out


def main(pa, pb, select, by, quantities):
    A, B = load(pa, select, by), load(pb, select, by)
    print(f"# configuration_dependence.py: A = {pa}; B = {pb}; rows {'; '.join(f'{c}={v}' for c, v in select)}; by {', '.join(by)}; "
          f"quantities {', '.join(quantities)}")
    missing = sorted(set(A) ^ set(B))
    for k in missing:
        print("only in", "A" if k in A else "B", k)
    same = differ = 0
    for k in sorted(set(A) & set(B)):
        for q in quantities:
            a, b = A[k], B[k]
            sa, sb = side(float(a[q + "_lo"]), float(a[q + "_hi"])), side(float(b[q + "_lo"]), float(b[q + "_hi"]))
            verdict = "the same reading under both configurations" if sa == sb else "the reading depends on the configuration"
            same += sa == sb
            differ += sa != sb
            print(f"{', '.join(k)} | {q}: A {float(a[EST[q]]):+.2f} [{float(a[q + '_lo']):+.2f}, {float(a[q + '_hi']):+.2f}] ({sa}); "
                  f"B {float(b[EST[q]]):+.2f} [{float(b[q + '_lo']):+.2f}, {float(b[q + '_hi']):+.2f}] ({sb}): {verdict}")
    print(f"{same} the same reading, {differ} depending on the configuration, {len(missing)} rows in one table only")
    return 1 if missing else 0


if __name__ == "__main__":
    o = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    sel = [tuple(p.split("=", 1)) for p in o.get("select", "").split(";") if p]
    sys.exit(main(a[0], a[1], sel, o["by"].split(","), o.get("quantities", "cost,viol").split(",")))
