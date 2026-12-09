"""What a change of memory size costs while it happens (R2-Maj-13). Development studies only; the overheads are modelled, not measured.

Memory belongs to a function version. A change publishes a version, allocates provisioned concurrency on it, and moves the alias. Two ways:
  overlap   the alias moves when the new pool is ready: for t_sw minutes the old version keeps serving with its capacity while the new
            pool is already billed. Service continues; the change takes effect t_sw minutes late.
  gap       the alias moves at once: for t_sw minutes the new version has no provisioned environment, every request goes on demand, and the
            allocating pool is billed all the same.
In both, the on-demand environments of the old version are lost at the move. `extra_gbs` is the capacity billed beyond what serves; its
initialisation is in the extended billing model already (a new version adds its whole pool). t_sw = 0 is the published simulator."""
import numpy as np


class Switching:
    def __init__(self, t_sw: int, mode: str, gb):
        if mode not in ("overlap", "gap"):
            raise ValueError(mode)
        self.t, self.mode, self.gb = int(t_sw), mode, gb      # gb: GB per memory index

    def start(self, cfg):
        self.mi = self.P = None                               # what is serving
        self.left, self.gen, self.extra_gbs, self.switches = 0, 0, 0.0, 0
        self.target = None                                    # memory index being allocated

    def minutes(self, k, P, mi, n):
        P = np.asarray(P, float)
        if self.mi is None:
            self.mi, self.P = mi, P
        Pm, mm, gg = np.zeros((n, len(P))), np.zeros(n, np.int64), np.zeros(n, np.int64)
        if mi != (self.mi if self.target is None else self.target):     # a new change, or one that replaces a pending one
            self.switches += 1
            self.target, self.left = (mi, self.t) if mi != self.mi or self.mode == "gap" else (None, 0)
            if self.mode == "gap":
                self.mi, self.gen = mi, self.gen + 1
        for j in range(n):
            if self.target is not None and self.left == 0:
                if self.mode == "overlap":
                    self.mi, self.gen = self.target, self.gen + 1
                self.target = None
            if self.target is None:
                self.P = P
                Pm[j] = P
            else:                                             # allocating: the new pool is billed and does not serve
                Pm[j] = self.P if self.mode == "overlap" else 0.0
                self.extra_gbs += float(P.sum()) * self.gb[mi] * 60.0
                self.left -= 1
            mm[j], gg[j] = self.mi, self.gen
        return Pm, mm, gg
