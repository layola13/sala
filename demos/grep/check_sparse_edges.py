"""Ordinary valid literal/text and binary-file regression; test-owned disk files."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--binary',type=Path,required=True)
p.add_argument('--work',type=Path,required=True)
a=p.parse_args();binary=a.binary.resolve(strict=True);a.work.mkdir(exist_ok=True,parents=True)
pat=b'Qtz42-Needle';n=9*1024*1024+51
with tempfile.TemporaryDirectory(dir=a.work)as name:
 d=Path(name)
 base=bytearray((b'v'*79+b'\n')*(n//80)+b'v'*(n%80))
 for point in [999,1022,1023,2044,65532,262138,n//4-6,n//2-6,3*n//4-6,n-21]:
  # Complete lines may cross 1 KiB/whole-worker boundaries.
  base[point:point+len(pat)]=pat
 (d/'lines').write_bytes(base)
 (d/'long').write_bytes(b'z'*1_100_000+pat+b'z'*1_100_000+b'\n'+b'x'*7_000_000+pat)
 for nm in ['lines','long']:
  for threads in ['1','4']:
   env=dict(os.environ,LC_ALL='C',SAGREP_THREADS=threads)
   for opts in [[],['-n'],['-c'],['-i'],['-l']]:
    args=opts+['--',pat.decode(),nm];x=subprocess.run(['grep','-F',*args],cwd=d,env=env,capture_output=True,check=True)
    y=subprocess.run([binary,*args],cwd=d,env=env,capture_output=True,check=True)
    assert (x.stdout,x.stderr)==(y.stdout,y.stderr),(nm,threads,opts)
 (d/'late').write_bytes(base+b'\x00')
 for t in ['1','4']:
  z=subprocess.run([binary,'--',pat.decode(),'late'],cwd=d,env=dict(os.environ,LC_ALL='C',SAGREP_THREADS=t),capture_output=True)
  assert z.returncode==0 and z.stdout==b'' and z.stderr==b'Binary file late matches\n'
print('PASS 20 exact normal grep results plus two complete late-NUL decisions.')
