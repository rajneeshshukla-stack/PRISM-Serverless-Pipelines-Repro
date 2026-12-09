#!/usr/bin/env python3
"""Build round3/native/des_engine.c as a shared library next to it.

The science environment has no compiler, so the default is the `ziglang` wheel (a self-contained C compiler) installed
in a separate tools environment; any C compiler works, because the code is plain C99 and the tests check the result.
  python round3/native/build.py                    # zig, for this platform
  python round3/native/build.py --target=linux     # cross-build for Linux x86-64
  CC=gcc python round3/native/build.py             # another compiler
-O2 with contraction off and no fast-math: IEEE double arithmetic, in the order written.
"""
import hashlib
import os
import platform
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "des_engine.c")
FLAGS = ["-std=c99", "-O2", "-ffp-contract=off", "-fno-fast-math", "-Wall", "-Wextra", "-shared"]
TARGETS = {"windows": ("des_engine.dll", ["-target", "x86_64-windows-gnu", "-mcpu=baseline"]),
           "linux": ("libdes_engine.so", ["-target", "x86_64-linux-gnu.2.28", "-mcpu=baseline", "-fPIC"])}


def main():
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    target = opts.get("target", platform.system().lower())
    name, tflags = TARGETS[target]
    out = os.path.join(HERE, name)
    cc = os.environ.get("CC")
    if cc:
        cmd = [cc, *FLAGS, *(["-fPIC"] if target == "linux" else []), "-o", out, SRC]
    else:
        cmd = [sys.executable, "-m", "ziglang", "cc", *FLAGS, *tflags, "-o", out, SRC]
    subprocess.run(cmd, check=True)
    for junk in ("des_engine.lib", "des_engine.pdb"):
        p = os.path.join(HERE, junk)
        if os.path.exists(p):
            os.remove(p)
    for p in (SRC, out):
        print(hashlib.sha256(open(p, "rb").read()).hexdigest(), os.path.basename(p))


if __name__ == "__main__":
    main()
