#!/usr/bin/env python3
# M8: external trace INDEPENDENT-criterion analysis (referee M8).
# Protocol: first half = training, second half = evaluation.
#  - static LFU: preload cache with train top-k by frequency, no eviction
#  - LRU: cold-start dynamic on eval
#  - Belady MIN: offline-optimal eviction on eval (upper bound, independent
#    of the frequency criterion)
# sizes all = 1 => request- = bytes-weighted. Report miss ratios.
import subprocess, heapq, os
from collections import OrderedDict, Counter

TRACE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'b11_cache', 'data', 'wiki2007_prefix96M.csv.zst')
N = 3_000_000
reqs = []
proc = subprocess.Popen(['zstd', '-dc', TRACE], stdout=subprocess.PIPE, text=True, errors='replace')
for i, line in enumerate(proc.stdout):
    if i >= N:
        break
    p = line.split(',')
    if len(p) >= 2:
        reqs.append(p[1])
proc.kill()
n = len(reqs)
half = n // 2
train, ev = reqs[:half], reqs[half:]
uniq = len(set(reqs))
print(f'requests={n} uniq={uniq} eval={len(ev)}')
FRACS = [0.01, 0.05, 0.10, 0.20]
KS = [max(10, int(uniq * f)) for f in FRACS]
freq_train = Counter(train)
topk_train = set(x for x, _ in freq_train.most_common(max(KS)))
ev_counter = Counter(ev)
n_ev = len(ev)

def static_lfu_hit(k):
    sel = [x for x, _ in freq_train.most_common(k)]
    return sum(ev_counter[x] for x in sel) / n_ev

def lru_hit(k):
    cache = OrderedDict()
    hit = 0
    for r in ev:
        if r in cache:
            hit += 1
            cache.move_to_end(r)
        else:
            if len(cache) >= k:
                cache.popitem(last=False)
            cache[r] = None
    return hit / n_ev

def belady_hit(k):
    m = len(ev)
    nxt = [m] * m
    pos = {}
    for i in range(m - 1, -1, -1):
        nxt[i] = pos.get(ev[i], m)
        pos[ev[i]] = i
    in_cache = set()
    heap = []
    hit = 0
    for i, r in enumerate(ev):
        if r in in_cache:
            hit += 1
        else:
            if len(in_cache) >= k:
                while heap:
                    nu, victim = heapq.heappop(heap)
                    if victim in in_cache:
                        in_cache.discard(victim)
                        break
            in_cache.add(r)
        heapq.heappush(heap, (-nxt[i], r))
    return hit / n_ev

print('k        frac    staticLFU  LRU      MIN      LFU-MIN(pp)  LRU-MIN(pp)')
for f, k in zip(FRACS, KS):
    h_f = static_lfu_hit(k)
    h_l = lru_hit(k)
    h_m = belady_hit(k)
    print(f'{k:<8} {f:<7} {h_f:.4f}    {h_l:.4f}   {h_m:.4f}   {(h_f-h_m)*100:+.2f}      {(h_l-h_m)*100:+.2f}')
print('done')
