/* Event-level engine for the Round-3 closed-loop runs: a C port of prism_repro.des (_route, _EventEngine,
 * _ObservedTelemetry), built to be bit-identical to that Python code, which stays the reference.
 *
 * Same semantics, line for line:
 *   - a request takes a free provisioned environment if fewer than P are busy (loss routing);
 *   - otherwise an idle on-demand environment of the same memory version, last in first out, within the keep-alive;
 *   - otherwise it cold-starts, and the new environment is busy for initialisation + execution;
 *   - stage finish + orchestration delay is the next stage's arrival; ties go by the upstream routing position.
 * Arithmetic is IEEE double in the reference's order ((t + z) + x, (x * g) * price, ...). Compile without fast-math and
 * without contraction (see build.py). Cost terms are summed with NumPy's pairwise algorithm, streamed, so that totals
 * equal numpy.sum over the reference's per-request arrays. round3/tests/test_engine.py checks all of this.
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API __attribute__((visibility("default")))
#endif

typedef int64_t i64;
typedef struct { double f; i64 g; } Ent;           /* on-demand environment: (finish or idle-since time, version) */
typedef struct { double t; i64 q, r; } Pnd;        /* pending stage arrival: time, upstream position, request id */
typedef struct { double *a; i64 n, cap; } HeapD;
typedef struct { Ent *a; i64 n, cap; } HeapE;
typedef struct { Pnd *a; i64 n, cap; } HeapP;
typedef struct { Ent *a; i64 head, tail, cap; } Deq;

static int oom = 0;

static void *grow(void *p, i64 *cap, size_t sz) {
    i64 c = *cap ? *cap * 2 : 256;
    void *q = realloc(p, (size_t)c * sz);
    if (!q) { oom = 1; return p; }
    *cap = c;
    return q;
}

/* ---- min-heaps ---- */
static void dpush(HeapD *h, double v) {
    if (h->n == h->cap) { h->a = grow(h->a, &h->cap, sizeof(double)); if (oom) return; }
    i64 i = h->n++;
    while (i > 0) { i64 p = (i - 1) >> 1; if (h->a[p] <= v) break; h->a[i] = h->a[p]; i = p; }
    h->a[i] = v;
}
static double dpop(HeapD *h) {
    double top = h->a[0], v = h->a[--h->n];
    i64 n = h->n, i = 0;
    for (;;) {
        i64 c = 2 * i + 1;
        if (c >= n) break;
        if (c + 1 < n && h->a[c + 1] < h->a[c]) c++;
        if (v <= h->a[c]) break;
        h->a[i] = h->a[c]; i = c;
    }
    if (n > 0) h->a[i] = v;
    return top;
}
static inline int elt(Ent a, Ent b) { return a.f < b.f || (a.f == b.f && a.g < b.g); }
static void epush(HeapE *h, Ent v) {
    if (h->n == h->cap) { h->a = grow(h->a, &h->cap, sizeof(Ent)); if (oom) return; }
    i64 i = h->n++;
    while (i > 0) { i64 p = (i - 1) >> 1; if (!elt(v, h->a[p])) break; h->a[i] = h->a[p]; i = p; }
    h->a[i] = v;
}
static Ent epop(HeapE *h) {
    Ent top = h->a[0], v = h->a[--h->n];
    i64 n = h->n, i = 0;
    for (;;) {
        i64 c = 2 * i + 1;
        if (c >= n) break;
        if (c + 1 < n && elt(h->a[c + 1], h->a[c])) c++;
        if (!elt(h->a[c], v)) break;
        h->a[i] = h->a[c]; i = c;
    }
    if (n > 0) h->a[i] = v;
    return top;
}
static inline int plt(Pnd a, Pnd b) { return a.t < b.t || (a.t == b.t && a.q < b.q); }
static void ppush(HeapP *h, Pnd v) {
    if (h->n == h->cap) { h->a = grow(h->a, &h->cap, sizeof(Pnd)); if (oom) return; }
    i64 i = h->n++;
    while (i > 0) { i64 p = (i - 1) >> 1; if (!plt(v, h->a[p])) break; h->a[i] = h->a[p]; i = p; }
    h->a[i] = v;
}
static Pnd ppop(HeapP *h) {
    Pnd top = h->a[0], v = h->a[--h->n];
    i64 n = h->n, i = 0;
    for (;;) {
        i64 c = 2 * i + 1;
        if (c >= n) break;
        if (c + 1 < n && plt(h->a[c + 1], h->a[c])) c++;
        if (!plt(h->a[c], v)) break;
        h->a[i] = h->a[c]; i = c;
    }
    if (n > 0) h->a[i] = v;
    return top;
}
static void qappend(Deq *q, Ent v) {
    if (q->tail == q->cap) {
        if (q->head > q->cap / 2) {
            memmove(q->a, q->a + q->head, (size_t)(q->tail - q->head) * sizeof(Ent));
            q->tail -= q->head; q->head = 0;
        } else { q->a = grow(q->a, &q->cap, sizeof(Ent)); if (oom) return; }
    }
    q->a[q->tail++] = v;
}

/* ---- NumPy pairwise summation, streamed ---- */
#define PW 128
typedef struct { i64 *size; double *res; i64 nleaf, cap, cur, i; double r[8], acc; } Pw;
static void pw_leaves(Pw *p, i64 n) {
    if (n <= PW) {
        if (p->nleaf == p->cap) {
            i64 c1 = p->cap, c2 = p->cap;
            p->size = grow(p->size, &c1, sizeof(i64)); p->res = grow(p->res, &c2, sizeof(double)); p->cap = c1;
            if (oom) return;
        }
        p->size[p->nleaf++] = n;
    } else { i64 n2 = n / 2; n2 -= n2 % 8; pw_leaves(p, n2); pw_leaves(p, n - n2); }
}
static void pw_init(Pw *p, i64 n) { memset(p, 0, sizeof *p); p->acc = -0.0; if (n > 0) pw_leaves(p, n); }
static inline void pw_add(Pw *p, double v) {
    i64 n = p->size[p->cur], i = p->i;
    if (n < 8) p->acc = (i == 0 ? -0.0 : p->acc) + v;
    else if (i < 8) p->r[i] = v;
    else if (i < n - n % 8) p->r[i & 7] += v;
    else {
        if (i == n - n % 8) p->acc = ((p->r[0] + p->r[1]) + (p->r[2] + p->r[3])) + ((p->r[4] + p->r[5]) + (p->r[6] + p->r[7]));
        p->acc += v;
    }
    p->i = ++i;
    if (i == n) {
        if (n >= 8 && n % 8 == 0)
            p->acc = ((p->r[0] + p->r[1]) + (p->r[2] + p->r[3])) + ((p->r[4] + p->r[5]) + (p->r[6] + p->r[7]));
        p->res[p->cur++] = p->acc; p->i = 0;
    }
}
static double pw_fold(Pw *p, i64 n, i64 *k) {
    if (n <= PW) return p->res[(*k)++];
    i64 n2 = n / 2; n2 -= n2 % 8;
    double a = pw_fold(p, n2, k);
    double b = pw_fold(p, n - n2, k);
    return a + b;
}
static double pw_total(Pw *p, i64 n) { i64 k = 0; return n > 0 ? 0.0 + pw_fold(p, n, &k) : 0.0; }
static void pw_free(Pw *p) { free(p->size); free(p->res); }

/* ---- engine ---- */
typedef struct {
    HeapD pc, fin; HeapE od; HeapP pend; Deq idle;
    i64 cur_gen, seq; int has_gen; double level;
    Pw sex, sini;
    double gbs_pc, gbs_od, gbs_init;
    i64 n_pc, n_od, n_cold;
} Stage;

typedef struct {
    i64 S, n, n_min, next0, want_k;
    double KA, T;
    const double *arrival;
    const float *ex, *ov, *init;      /* (S, n) */
    const double **zpre;              /* per memory index: (S, n) seconds, or NULL -> init * ini[mi] */
    i64 nmem;
    double *d, *ini, *g;              /* d, g: (S, nmem); ini: (nmem) */
    double p_od, p_pcd;
    double *arrv, *nod, *cold, *K;    /* telemetry (n_min, S), caller-owned */
    double *done; uint8_t *ncold;     /* per request, caller-owned */
    Stage *st;
} Eng;

API i64 r3_abi(void) { return 5; }

API void *r3_new(i64 S, i64 n, i64 n_min, double KA, const double *arrival, const float *ex, const float *ov,
                 const float *init, i64 nmem, const double *d, const double *ini, const double *g, double p_od,
                 double p_pcd, double *arrv, double *nod, double *cold, double *K, double *done, uint8_t *ncold) {
    Eng *e = calloc(1, sizeof(Eng));
    if (!e) return NULL;
    oom = 0;
    e->S = S; e->n = n; e->n_min = n_min; e->KA = KA; e->T = n_min * 60.0;
    e->arrival = arrival; e->ex = ex; e->ov = ov; e->init = init; e->nmem = nmem;
    e->d = malloc(sizeof(double) * (size_t)(S * nmem)); e->ini = malloc(sizeof(double) * (size_t)nmem);
    e->g = malloc(sizeof(double) * (size_t)(S * nmem)); e->zpre = calloc((size_t)nmem, sizeof(double *));
    e->st = calloc((size_t)S, sizeof(Stage));
    if (!e->d || !e->ini || !e->g || !e->zpre || !e->st) return NULL;
    memcpy(e->d, d, sizeof(double) * (size_t)(S * nmem)); memcpy(e->ini, ini, sizeof(double) * (size_t)nmem);
    memcpy(e->g, g, sizeof(double) * (size_t)(S * nmem));
    e->p_od = p_od; e->p_pcd = p_pcd; e->want_k = 1;
    e->arrv = arrv; e->nod = nod; e->cold = cold; e->K = K; e->done = done; e->ncold = ncold;
    for (i64 s = 0; s < S; s++) { pw_init(&e->st[s].sex, n); pw_init(&e->st[s].sini, n); }
    return oom ? NULL : e;
}

API void r3_set_z(void *h, i64 mi, const double *z) { ((Eng *)h)->zpre[mi] = z; }

/* Peak concurrency per minute is read by concurrency-tracking policies only; without it K stays zero. */
API void r3_want_k(void *h, i64 on) { ((Eng *)h)->want_k = on; }

static inline void route(Eng *e, i64 s, Stage *q, double t, i64 r, double P, i64 mi, i64 gen) {
    const i64 n = e->n;
    const double x = (double)e->ex[s * n + r] * e->d[s * e->nmem + mi], g = e->g[s * e->nmem + mi];
    const double z = e->zpre[mi] ? e->zpre[mi][s * n + r] : (double)e->init[s * n + r] * e->ini[mi];
    double f, price, ci = 0.0;
    while (q->pc.n && q->pc.a[0] <= t) dpop(&q->pc);
    if ((double)q->pc.n < P) {
        f = t + x; dpush(&q->pc, f); price = e->p_pcd;
        q->n_pc++; q->gbs_pc += x * g;
    } else {
        Deq *idle = &q->idle;
        if (!q->has_gen || gen != q->cur_gen) {        /* new memory version: idle environments of others are lost */
            q->has_gen = 1; q->cur_gen = gen;
            i64 w = 0;
            for (i64 i = idle->head; i < idle->tail; i++) if (idle->a[i].g == gen) idle->a[w++] = idle->a[i];
            idle->head = 0; idle->tail = w;
        }
        while (q->od.n && q->od.a[0].f <= t) { Ent v = epop(&q->od); if (v.g == gen) qappend(idle, v); }
        const double lim = t - e->KA;
        while (idle->head < idle->tail && idle->a[idle->head].f < lim) idle->head++;
        if (idle->head < idle->tail) { idle->tail--; f = t + x; }
        else {
            f = t + z + x; ci = 1.0;
            q->n_cold++; q->gbs_init += z * g; e->ncold[r]++;
        }
        Ent v = {f, gen}; epush(&q->od, v); price = e->p_od;
        q->n_od++; q->gbs_od += x * g;
        if (t < e->T) {
            i64 m = (i64)(t / 60.0);
            if (60.0 * (double)m > t) m--; else if (60.0 * (double)(m + 1) <= t) m++;
            e->nod[m * e->S + s] += 1.0; if (ci != 0.0) e->cold[m * e->S + s] += 1.0;
        }
    }
    pw_add(&q->sex, x * g * price);
    pw_add(&q->sini, z * g * ci * e->p_od);
    const double nxt = f + (double)e->ov[s * n + r];
    if (s + 1 < e->S) { Pnd v = {nxt, q->seq, r}; ppush(&e->st[s + 1].pend, v); }
    else e->done[r] = nxt;
    q->seq++;
    if (e->want_k) dpush(&q->fin, f);
}

/* Route every stage's arrivals in week minutes [m0, m1). Pm: (m1-m0, S) provisioned level per minute; mi, gen: memory
 * index and version per minute. Fills the telemetry of those minutes. */
API i64 r3_advance(void *h, i64 m0, i64 m1, const double *Pm, const i64 *mi, const i64 *gen) {
    Eng *e = h;
    const i64 S = e->S;
    for (i64 s = 0; s < S; s++) {
        Stage *q = &e->st[s];
        for (i64 m = m0; m < m1; m++) {
            const double lo = 60.0 * (double)m, hi = 60.0 * (double)(m + 1), P = Pm[(m - m0) * S + s];
            while (q->fin.n && q->fin.a[0] < lo) { dpop(&q->fin); q->level -= 1.0; }
            double peak = q->level, cnt = 0.0;
            for (;;) {
                double t; i64 r;
                if (s == 0) {
                    if (e->next0 >= e->n || e->arrival[e->next0] >= hi) break;
                    r = e->next0++; t = e->arrival[r];
                } else {
                    if (!q->pend.n || q->pend.a[0].t >= hi) break;
                    Pnd v = ppop(&q->pend); t = v.t; r = v.r;
                }
                while (q->fin.n && q->fin.a[0] < t) { dpop(&q->fin); q->level -= 1.0; }
                q->level += 1.0; cnt += 1.0;
                if (q->level > peak) peak = q->level;
                route(e, s, q, t, r, P, mi[m - m0], gen[m - m0]);
            }
            e->K[m * S + s] = peak;
            e->arrv[m * S + s] = cnt;
        }
        if (oom) return -1;
    }
    return 0;
}

/* Route what is still on its way after the horizon, under the last minute's setting (no telemetry). */
API i64 r3_drain(void *h, const double *P, i64 mi, i64 gen) {
    Eng *e = h;
    for (i64 s = 0; s < e->S; s++) {
        Stage *q = &e->st[s];
        for (;;) {
            double t; i64 r;
            if (s == 0) { if (e->next0 >= e->n) break; r = e->next0++; t = e->arrival[r]; }
            else { if (!q->pend.n) break; Pnd v = ppop(&q->pend); t = v.t; r = v.r; }
            route(e, s, q, t, r, P[s], mi, gen);
        }
        if (oom) return -1;
    }
    return 0;
}

/* out: per stage (S, 9): sum of execution cost, sum of init cost, GB-s on provisioned, on-demand and init, executions
 * on provisioned and on-demand capacity, cold starts, requests routed. */
API void r3_results(void *h, double *out) {
    Eng *e = h;
    for (i64 s = 0; s < e->S; s++) {
        Stage *q = &e->st[s];
        double *o = out + 9 * s;
        o[0] = pw_total(&q->sex, e->n); o[1] = pw_total(&q->sini, e->n);
        o[2] = q->gbs_pc; o[3] = q->gbs_od; o[4] = q->gbs_init;
        o[5] = (double)q->n_pc; o[6] = (double)q->n_od; o[7] = (double)q->n_cold; o[8] = (double)q->seq;
    }
}

API double r3_pairwise_sum(const double *a, i64 n) {   /* for the tests */
    Pw p; oom = 0; pw_init(&p, n);
    for (i64 i = 0; i < n; i++) pw_add(&p, a[i]);
    double r = pw_total(&p, n);
    pw_free(&p);
    return r;
}

API void r3_free(void *h) {
    Eng *e = h;
    if (!e) return;
    for (i64 s = 0; s < e->S; s++) {
        Stage *q = &e->st[s];
        free(q->pc.a); free(q->fin.a); free(q->od.a); free(q->pend.a); free(q->idle.a);
        pw_free(&q->sex); pw_free(&q->sini);
    }
    free(e->st); free(e->d); free(e->ini); free(e->g); free((void *)e->zpre); free(e);
}
