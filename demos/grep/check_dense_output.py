"""Verify serial/ordered writer equivalence on valid file contents, not speeds."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--binary',type=Path,required=True);p.add_argument('--work',type=Path,required=True)
a=p.parse_args();binary=a.binary.resolve(strict=True);a.work.mkdir(exist_ok=True,parents=True)
with tempfile.TemporaryDirectory(dir=a.work)as temp:
 d=Path(temp);line=b'needle one needle two; pointer\nmiss without token\nNEEdLe mixed\n\n'
 data=line*147000+b'a'*(132*1024)+b'needle'+b'b'*145777+b'\nlast needs needle';assert len(data)>8*1024*1024
 (d/'ordered').write_bytes(data)
 for mode in ['1','4']:
  e=dict(os.environ,LC_ALL='C',SAGREP_THREADS=mode)
  for flag in [[],['-i']]:
   args=flag+['--','needle','ordered'];ref=subprocess.run(['grep','-F',*args],capture_output=True,env=e,cwd=d,check=True)
   got=subprocess.run([binary,*args],capture_output=True,env=e,cwd=d,check=True)
   assert(ref.stdout,ref.stderr)==(got.stdout,got.stderr)
   with (d/'redirect').open('wb')as f:r=subprocess.run([binary,*args],stdout=f,stderr=subprocess.PIPE,env=e,cwd=d,check=True)
   assert (d/'redirect').read_bytes()==ref.stdout and not r.stderr
 (d/'binary').write_bytes(data+b'\0')
 for flag in [[],['-i']]:
  got=subprocess.run([binary,*flag,'needle','binary'],capture_output=True,env=dict(os.environ,LC_ALL='C'),cwd=d)
  assert got.returncode==0 and not got.stdout and got.stderr==b'Binary file binary matches\n'
print('PASS 8 complete ordered pipe/file outputs (including a >128 KiB line and no final newline); two binary outputs suppressed.')
