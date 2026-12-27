#!/usr/bin/env python3
import os, math, random
from collections import defaultdict

BASE = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'b3c_runs')
CASES = [(s, t) for s in (43, 44, 45) for t in ('0.05', '0.10', '0.20')]

def load_trans(run):
    snaps = defaultdict(dict)
    for line in open(os.path.join(BASE, run, 'trans.tsv'), encoding='utf-8'):
        parts = line.rstrip('\n').split('\t')
        if len(parts) == 4:
            snaps[int(parts[0])][(parts[1], parts[2])] = int(parts[3])
    return snaps

def A_C(mat):
    T = sum(mat.values())
    if T <= 0:
        return 0.0
    pa = defaultdict(float); pb = defaultdict(float); pab = {}
    for (a, b), n in mat.items():
        pr = n / T
        pab[(a, b)] = pr; pa[a] += pr; pb[b] += pr
    I = 0.0
    for (a, b), pr in pab.items():
        if pr > 0 and pa[a] > 0 and pb[b] > 0:
            I += pr * math.log2(pr / (pa[a] * pb[b]))
    H = -sum(pr * math.log2(pr) for pr in pb.values() if pr > 0)
    return I / H if H > 0 else 0.0

def load_states(run):
    per = {}
    for line in open(os.path.join(BASE, run, 'act.tsv'), encoding='utf-8'):
        parts = line.rstrip('\n').split('\t')
        if len(parts) != 4:
            continue
        per[(int(parts[0]), parts[1])] = (float(parts[2]), parts[3] == 'F')
    return per

def fidelity_gap(states, t):
    # library state at window boundary t: last sample <= t per concept
    latest = {}
    for (step, c), v in states.items():
        if step <= t and (c not in latest or latest[c][0] < step):
            latest[c] = (step, v[0], v[1])
    lib = {c: (v[1], v[2]) for c, v in latest.items()}
    tot = sum(s for s, _ in lib.values())
    if tot <= 0:
        return None
    def cost(cs):
        out = 0.0
        for c in cs:
            p = lib[c][0] / tot
            if p > 0:
                out += -p * math.log2(p)
        return out
    frozen = [c for c, (_, f) in lib.items() if f]
    if not frozen:
        return 0.0, 0.0, 0.0
    k = len(frozen)
    by_cost = sorted(lib, key=lambda c: (-(lib[c][0] / tot) * math.log2(lib[c][0] / tot) if lib[c][0] > 0 else 0.0))
    opt_set = by_cost[:k]
    d_frozen = cost(frozen)
    d_opt = cost(opt_set)
    return d_opt, d_frozen, d_opt - d_frozen

def spearman(xs, ys):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        rk = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = (i + j) / 2.0 + 1.0
            for k2 in range(i, j + 1):
                rk[order[k2]] = avg
            i = j + 1
        return rk
    rx = ranks(xs); ry = ranks(ys)
    n = len(xs); mx = sum(rx) / n; my = sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else 0.0

def rho_p(xs, ys):
    rho = spearman(xs, ys)
    random.seed(7)
    y2 = list(ys); ge = 0; N = 5000
    for _ in range(N):
        random.shuffle(y2)
        if abs(spearman(xs, y2)) >= abs(rho):
            ge += 1
    return rho, ge / N

print('case         nwin  rho(fidelity) p     |i-pass|  rho(time)  |ii-pass|  A/C_final  A/C_max')
ci_pass = 0
cii_pass = 0
details = []
for seed, th in CASES:
    run = f's{seed}_t{th}'
    trans = load_trans(run)
    states = load_states(run)
    wins = sorted(trans)
    rows = []
    for t in wins:
        ac = A_C(trans[t])
        fg = fidelity_gap(states, t)
        f = fg[2] if fg else None
        rows.append((t, f, ac))
    ok_rows = [r for r in rows if r[1] is not None]
    xs_f = [r[1] for r in ok_rows]
    ys_f = [r[2] for r in ok_rows]
    rho_f, p_f = rho_p(xs_f, ys_f) if len(ok_rows) >= 4 else (0.0, 1.0)
    xs_t = [r[0] for r in rows]
    ys_t = [r[2] for r in rows]
    rho_t, p_t = rho_p(xs_t, ys_t) if len(rows) >= 4 else (0.0, 1.0)
    i_ok = abs(rho_f) >= 0.65 and p_f < 0.05
    ac_final = rows[-1][2]
    ac_max = max(r[2] for r in rows)
    ii_ok = ac_final < ac_max
    if i_ok:
        ci_pass += 1
    if ii_ok:
        cii_pass += 1
    print(f'{run}  {len(rows):3d}  {rho_f:+.3f}    {p_f:.4f}  {"PASS" if i_ok else "fail"}   {rho_t:+.3f}   {"PASS" if ii_ok else "fail"}    {ac_final:.4f}   {ac_max:.4f}')
    details.append((run, rho_f, p_f, rho_t, i_ok, ii_ok))
print()
print(f'(i) fidelity-axis monotone: {ci_pass}/9 (declared fraction 90% -> need >=8/9)')
print(f'(i) verdict:', 'HOLDS at declared fraction' if ci_pass >= 8 else 'BREAKS in this family (per refutation clause)')
print(f'(ii) not maximized at s*: {cii_pass}/9 ->', 'HOLDS' if cii_pass >= 8 else 'does not hold at declared fraction')
sec_pass = sum(1 for d in details if abs(d[3]) >= 0.65 and True)
print(f'[secondary] time-axis |rho|>=0.65 count: {sec_pass}/9 (reported, not the claim axis)')
