"""Round-3 evaluation code: closed-loop runs on the native event engine, memory-configured comparators, the PRISM+screen
variant, diagnostic logging, the extended billing model and the statistics of PROTOCOL_v3. SIMULATION ONLY.

The controller, the baselines, the workload generator, the latency and risk models are prism_repro's, imported, not
copied. `prism_repro` is found next to this folder (prism-repro/src)."""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(REPO, "prism-repro", "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)
