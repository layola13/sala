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
 # Mixed-case and non-ASCII bytes on ordinary complete lines. Place the token
 # across the map chunk edge; -i must return original bytes, not folded text.
 case=bytearray(b'j'*n)
 for i in range(99,n,100):case[i]=10
 for pos,word in [(262140,b'aBc[9]'),(7_999_999,b'AbC[9]'),(n-12,b'ABC[9]')]:
  case[pos:pos+len(word)]=word
 case[262138]=0xc3;case[262139]=0xa9
 (d/'mixed').write_bytes(case)
 for pat2 in ['abc[9]','ABC[9]','[9]','MISSING']:
  args=['-i','--',pat2,'mixed'];x=subprocess.run(['grep','-F',*args],cwd=d,env=dict(os.environ,LC_ALL='C'),capture_output=True)
  y=subprocess.run([binary,*args],cwd=d,env=dict(os.environ,LC_ALL='C'),capture_output=True)
  assert(x.returncode,x.stdout,x.stderr)==(y.returncode,y.stdout,y.stderr)
 case[-1]=0;(d/'late').write_bytes(case)
 z=subprocess.run([binary,'-i','abc[9]','late'],cwd=d,capture_output=True)
 assert z.returncode==0 and not z.stdout and z.stderr==b'Binary file late matches\n'
print('PASS 20 exact edge results, 4 mixed-case results and 3 late-NUL decisions.')
