import csv, sys, os
d = sys.argv[1]
def edit(name, match, col, fn):
    p = os.path.join(d, name)
    with open(p, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh)); cols = list(rows[0].keys())
    hit = [r for r in rows if all(r[k] == v for k, v in match.items())]
    assert len(hit) == 1, (name, match, len(hit))
    old = hit[0][col]; hit[0][col] = fn(old); print("planted", name, match, col, old, "->", hit[0][col])
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, cols, lineterminator="\n"); w.writeheader(); w.writerows(rows)
edit("R3-T16_means.csv", {"startup_s": "8", "deadline_s": "14.5", "method": "QuantProv-q90"}, "cost", lambda x: f"{float(x) + 1:.6g}")
def swap(s):
    a = s.split(" "); i = next(i for i, t in enumerate(a) if "@" in t); p, m = a[i].split("@"); a[i] = p + "@" + ("2048" if m == "1024" else "1024"); return " ".join(a)
edit("R3-T16_means.csv", {"startup_s": "0.5", "deadline_s": "14.5", "method": "MemAdapt-q90"}, "selected", swap)
edit("R3-T16_paired.csv", {"startup_s": "6", "deadline_s": "14.5", "comparator": "QuantProv-q90"}, "base_weeks_met", lambda x: str(int(x) - 1))
