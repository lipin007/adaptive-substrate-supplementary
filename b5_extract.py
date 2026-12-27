#!/usr/bin/env python3
# B5 提取器: 逐 run 目录 -> CSV 行. 只读产物不改写 (L08 落盘后交账).
import os, re, sys, csv, glob

def parse_run(rundir):
    row = {'run_id': os.path.basename(rundir.rstrip('/'))}
    m = re.match(r's(\d+)_t([\d.]+)', row['run_id'])
    if m:
        row['seed'] = int(m.group(1)); row['theta'] = float(m.group(2))
    f = os.path.join(rundir, 'fluct.tsv')
    rows = [l.split('\t') for l in open(f, encoding='utf-8').read().strip().split('\n')]
    born_ev = sum(int(r[2]) for r in rows)
    erase_ev = sum(int(r[3]) for r in rows)
    frz = [int(r[4]) for r in rows]
    freeze_ct = sum(max(0, frz[i]-frz[i-1]) for i in range(1, len(frz)))
    react_ct = sum(max(0, frz[i-1]-frz[i]) for i in range(1, len(frz)))
    n = len(rows)
    row.update(steps=n, born_ev=born_ev, erase_ev=erase_ev, freeze_ct=freeze_ct,
               reactivate_ct=react_ct, frozen_final=frz[-1],
               concepts_alive_final=int(rows[-1][1]), Tstar_signal_final=float(rows[-1][6]))
    row['P_ev'] = round((born_ev+erase_ev)/n, 5)
    logp = os.path.join(rundir, 'run.log')
    log = open(logp, encoding='utf-8', errors='replace').read()
    m = re.search(r'出生累计 (\d+) \| 淘汰累计 (\d+)', log)
    if m:
        row['born_rows'] = int(m.group(1)); row['dead_rows'] = int(m.group(2))
        row['P_row'] = round((row['born_rows']+row['dead_rows'])/n, 5)
    m = re.search(r'T\*温度 ([\d.]+)', log)
    if m:
        row['T_star'] = float(m.group(1))
    m = re.search(r'会话 λ min/avg/max = ([\d.]+)/([\d.]+)/([\d.]+) \| 基准 ([\d.]+)', log)
    if m:
        lam_avg = float(m.group(2)); lam_ref = float(m.group(4))
        row.update(lambda_min=float(m.group(1)), lambda_avg=lam_avg,
                   lambda_max=float(m.group(3)), lambda_ref=lam_ref)
        row['lam_ratio'] = round(lam_avg/lam_ref, 4) if lam_ref > 0 else ''
        if row.get('theta') is not None:
            r_ = min(max(row['lam_ratio'], 0.25), 4.0)
            row['theta_eff_calc'] = round(row['theta']*r_, 4)
    snap = os.path.join(rundir, 'snap.tsv')
    if os.path.exists(snap):
        srows = [l.split('\t') for l in open(snap, encoding='utf-8').read().strip().split('\n')]
        fz = [float(r[1]) for r in srows if r[3].strip() == '1']
        row.update(snap_n=len(srows), snap_frozen=len(fz),
                   snap_frozen_mk_max=round(max(fz), 6) if fz else '')
    d = os.path.join(rundir, '_DONE')
    if os.path.exists(d):
        m = re.search(r'dur=(\d+)', open(d).read())
        if m: row['dur_s'] = int(m.group(1))
    return row

def main():
    base = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(base, 'b5_results.csv')
    run_dirs = sorted(glob.glob(os.path.join(base, 's*_t*')))
    rows = [parse_run(d) for d in run_dirs if os.path.exists(os.path.join(d, 'fluct.tsv'))]
    if not rows:
        print('no runs'); return
    keys = ['run_id','seed','theta','steps','concepts_alive_final','snap_n','snap_frozen','snap_frozen_mk_max',
            'T_star','Tstar_signal_final','born_ev','erase_ev','freeze_ct','reactivate_ct','frozen_final',
            'born_rows','dead_rows','P_ev','P_row','lambda_min','lambda_avg','lambda_max','lambda_ref','lam_ratio','theta_eff_calc','dur_s']
    with open(out, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction='ignore')
        w.writeheader()
        for r in rows: w.writerow(r)
    print('wrote', out, len(rows), 'runs')

if __name__ == '__main__':
    main()
