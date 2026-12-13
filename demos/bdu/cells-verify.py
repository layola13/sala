#!/usr/bin/env python3
"""Differential verify: run probe scripts with candidate binary, compare cells to ground truth."""
import json, os, re, subprocess, sys

BIN = os.path.abspath(sys.argv[1])
GT1 = sys.argv[2]; GT2 = sys.argv[3]
OUT = sys.argv[4]

def run_probe(script, outfile):
    r = subprocess.run(['python3', script, BIN, 'sadu', '--rebuild'], capture_output=True, text=True)
    open(outfile, 'w').write(r.stdout + r.stderr)
    return r.stdout

def parse_cells(text):
    cells = {}
    cur = None; rc = None; buf = []; err = ''
    def flush():
        if cur is not None:
            cells[cur] = (rc, '\n'.join(buf), err)
    for line in text.splitlines():
        m = re.match(r'== (\S+) rc=(\S+)', line)
        if m:
            flush(); cur = m.group(1); rc = m.group(2); buf = []; err = ''
        elif cur is not None:
            if line.startswith('--stderr: '):
                err = line[len('--stderr: '):]
            else:
                buf.append(line)
    flush()
    return cells

def norm_out(body):
    body = re.sub(r'scan=\d+ms', 'scan=Xms', body)
    body = re.sub(r'"scan_ms":\d+', '"scan_ms":0', body)
    body = re.sub(r'"timestamp":\d+', '"timestamp":0', body)
    lines = []
    for line in body.splitlines():
        if line.startswith('ORDER:'):
            parts = line[len('ORDER:'):].split('|')
            line = 'ORDER:' + '|'.join(norm_out(p) for p in parts)
            lines.append(line); continue
        s = line.strip()
        if s.startswith('[1,0,'):
            try:
                obj = json.loads(s)
                def scrub(o):
                    if isinstance(o, dict):
                        return {k: ('X' if k in ('progname','progver','timestamp','mtime','dev','ino') else scrub(v)) for k, v in o.items()}
                    if isinstance(o, list): return [scrub(x) for x in o]
                    return o
                line = json.dumps(scrub(obj), sort_keys=True, separators=(',', ':'))
            except Exception:
                pass
        elif s.startswith('{') and ('"root"' in s or '"total_bytes"' in s):
            try:
                line = json.dumps(json.loads(s), sort_keys=True, separators=(',', ':'))
            except Exception:
                pass
        lines.append(line)
    return '\n'.join(lines)

def ident(s):
    # GT outputs were recorded with the corpus under bdu-51163;
    # scrub the corpus root so abs-root cells compare content.
    s = s.replace('/media/vdb/xiaohuoji-work/bdu-51163/probe2-corpus', 'CORPUS2')
    s = s.replace('/media/vdb/xiaohuoji-work/sala-sagrep-49267/demos/bdu/probe2-corpus', 'CORPUS2')
    s = s.replace('/media/vdb/xiaohuoji-work/bdu-51163/probe-corpus', 'CORPUS1')
    s = s.replace('/media/vdb/xiaohuoji-work/sala-sagrep-49267/demos/bdu/probe-corpus', 'CORPUS1')
    s = s.replace('bdu:', 'PROG:').replace('sadu:', 'PROG:')
    s = s.replace('bdu 0.1.1', 'PROG V').replace('sadu 0.1.0', 'PROG V')
    s = s.replace('bdu [OPTIONS]', 'PROG [OPTIONS]').replace('sadu [OPTIONS]', 'PROG [OPTIONS]')
    return s

os.makedirs(OUT, exist_ok=True)
gt1 = parse_cells(open(GT1).read())
gt2 = parse_cells(open(GT2).read())
o1 = run_probe('bdu-probe.py', os.path.join(OUT, 'sadu1.txt'))
o2 = run_probe('bdu-probe2.py', os.path.join(OUT, 'sadu2.txt'))
s1 = parse_cells(o1); s2 = parse_cells(o2)

stats = {'identical': 0, 'rc_diff': 0, 'stdout_diff': 0, 'stderr_only': 0, 'missing': 0}
report = []
for name, gt, sd in [('p1', gt1, s1), ('p2', gt2, s2)]:
    for cell in sorted(gt):
        if cell not in sd:
            stats['missing'] += 1; report.append(f'{name}/{cell}: MISSING'); continue
        grc, gout, gerr = gt[cell]
        src, sout, serr = sd[cell]
        gout_n = ident(norm_out(gout)); sout_n = ident(norm_out(sout))
        gerr_n = ident(gerr); serr_n = ident(serr)
        if grc != src:
            stats['rc_diff'] += 1; report.append(f'{name}/{cell}: RC gt={grc} sadu={src}')
        elif gout_n != sout_n:
            stats['stdout_diff'] += 1; report.append(f'{name}/{cell}: STDOUT')
            open(os.path.join(OUT, f'{name}-{cell}-gt.txt'), 'w').write(gout_n)
            open(os.path.join(OUT, f'{name}-{cell}-sadu.txt'), 'w').write(sout_n)
        elif gerr_n != serr_n:
            stats['stderr_only'] += 1; report.append(f'{name}/{cell}: STDERR gt={gerr_n!r} sadu={serr_n!r}')
        else:
            stats['identical'] += 1
print(json.dumps(stats))
print('\n'.join(report))
open(os.path.join(OUT, 'report.txt'), 'w').write(json.dumps(stats) + '\n' + '\n'.join(report))
