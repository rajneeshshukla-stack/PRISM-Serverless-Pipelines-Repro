"""One process per job, at most `workers` at a time.

Memory is returned after every job, and a job that crashes is reported without stalling the others. ProcessPoolExecutor with max_tasks_per_child can
stop replacing its workers in Python 3.12 (python/cpython#115634): a run then waits for ever without an error."""
import multiprocessing as mp
import traceback
from multiprocessing.connection import wait


def _child(conn, fn, args):
    try:
        r = (True, fn(*args))
    except BaseException:
        r = (False, traceback.format_exc())
    conn.send(r)
    conn.close()


def run(fn, jobs, workers):
    """Yields (job, ok, result or traceback) as jobs finish. fn must be importable; its result must be picklable."""
    ctx, todo, live = mp.get_context("spawn"), list(jobs)[::-1], {}
    try:
        while todo or live:
            while todo and len(live) < workers:
                j = todo.pop()
                r, w = ctx.Pipe(duplex=False)
                p = ctx.Process(target=_child, args=(w, fn, j))
                p.start()
                w.close()                                    # the child holds the only writing end: its death is an end of file
                live[r] = (p, j)
            for r in wait(list(live)):
                p, j = live.pop(r)
                try:
                    ok, res = r.recv()
                except EOFError:
                    p.join()
                    ok, res = False, f"the process ended with code {p.exitcode} before returning a result"
                r.close()
                p.join()
                yield j, ok, res
    finally:
        for p, _ in live.values():
            p.terminate()
