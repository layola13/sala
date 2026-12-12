import re
def parse(path):
    cells={}; order=[]; cur=None; buf=[]
    for line in open(path, encoding='utf-8', errors='replace'):
        line=line.rstrip('\n')
        m=re.match(r'== (\S+) rc=(-?\d+)', line) or re.match(r'== (\S+) TIMEOUT', line)
        if m:
            if cur: cells[cur]=buf
            cur=m.group(1); order.append(cur)
            buf=[('rc', m.group(2) if m.lastindex and m.lastindex>=2 else 'TIMEOUT')]
        elif cur:
            buf.append(('err', line[10:]) if line.startswith('--stderr: ') else ('out', line))
    if cur: cells[cur]=buf
    return order, {k:([x[1] for x in v if x[0]=='rc'][0],[x[1] for x in v if x[0]=='out'],[x[1] for x in v if x[0]=='err']) for k,v in cells.items()}
base='verify-out/'
for n in (1,2,3):
    ob,nb=parse(base+f'r{n}-bfd.txt'); os_,ns=parse(base+f'r{n}-safd.txt'); oa,na=parse(base+f'r{n}-asm.txt')
    same=0; rcd=[]; outd=[]; errd=[]
    for name in ob:
        b=nb.get(name); s=ns.get(name)
        if s is None: outd.append(name); continue
        if b[0]!=s[0]: rcd.append((name,b[0],s[0]))
        if b[1]!=s[1]: outd.append(name)
        if b[2]!=s[2]: errd.append(name)
        if b==s: same+=1
    adiff=[name for name in ob if na.get(name)!=ns.get(name)]
    print(f'ROUND{n} cells={len(ob)} exact_same={same} rc_diff={len(rcd)} stdout_diff={len(outd)} stderr_diff={len(errd)} asm_vs_llvm_diff={len(adiff)}')
    print(' rc_diff:', rcd[:40]); print(' stdout_diff:', outd[:80]); print(' stderr_diff:', errd[:80]); print(' asm_vs_llvm:', adiff[:40])
with open(base+'diff-detail.txt','w') as f:
    for n in (1,2,3):
        ob,nb=parse(base+f'r{n}-bfd.txt'); os_,ns=parse(base+f'r{n}-safd.txt')
        for name in ob:
            b=nb.get(name); s=ns.get(name)
            if b==s: continue
            f.write(f'=== r{n} {name} bfd_rc={b[0]} safd_rc={s[0]}\n')
            bs=set(b[1]); ss=set(s[1])
            f.write(f' only_bfd({len(bs-ss)}): {sorted(bs-ss)[:12]}\n')
            f.write(f' only_safd({len(ss-bs)}): {sorted(ss-bs)[:12]}\n')
            if b[2]!=s[2]: f.write(f' bfd_err={b[2]} safd_err={s[2]}\n')
print('detail written')
