"""Unscored decomposition on actual pinned sci/src, with ordinary local search terms."""
import argparse,csv,hashlib,itertools,os,subprocess,time
from pathlib import Path as P
p=argparse.ArgumentParser();p.add_argument('--old',required=True,type=P);p.add_argument('--candidate',required=True,type=P);p.add_argument('--bgrep',required=True,type=P);p.add_argument('--fixtures',required=True,type=P);p.add_argument('--out',required=True,type=P);p.add_argument('--rounds',type=int,default=21);a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);root=a.fixtures.resolve()/'src';tmp=out/'scratch';tmp.mkdir();home=out/'home';home.mkdir();os.sched_setaffinity(0,set(range(8)));env={k:v for k,v in os.environ.items()if not k.startswith(('BGREP_','RIPGREP_','SAGREP_'))};env.update(LC_ALL='C',HOME=str(home),TMPDIR=str(tmp))
bins={'old':a.old.resolve(),'candidate':a.candidate.resolve(),'blood':a.bgrep.resolve()};assert hashlib.sha256(bins['blood'].read_bytes()).hexdigest()=='e1aa45f3da3e555dc3f527d966c91f3a3d182172fea065641beec6cd7240e8a7'
canon=lambda bs:b'\n'.join(sorted(line.removeprefix(b'./')for line in bs.split(b'\n')))
terms={'no match':'winter picnic scheduled in May','rare':'error.OutOfMemory','medium':'pub fn','common':'allocator'}
def args(k,term):
 return [bins[k],*(['-F','--no-config','--no-unicode','--color=never','--no-heading','--hidden','--no-ignore','--with-filename','-j','8']if k=='blood'else ['-F','-r']),'--',term,'.']
perm=list(itertools.permutations(bins))
with (out/'rows.csv').open('w',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow('term mode round order arm wall_ns user_s sys_s nvcsw nivcsw exit stdout_bytes canonical_sha256 load1 utc'.split())
 for ix,(tag,term)in enumerate(terms.items()):
  ref=subprocess.run(['grep','-F','-r','--',term,'.'],cwd=root,env=env,capture_output=True,check=False)
  status=1 if tag=='no match'else 0;assert ref.returncode==status and not ref.stderr
  golden=canon(ref.stdout);h=hashlib.sha256(golden).hexdigest()
  for k in bins:
   r=subprocess.run(args(k,term),env=env,cwd=root,capture_output=True);assert r.returncode==status and not r.stderr and canon(r.stdout)==golden
  for ix2,mode in enumerate(['pipe','file']):
   for i in range(-1,a.rounds):
    for j,k in enumerate(perm[(i+ix+ix2*3)%6]):
     drain=None;fs=None
     if mode=='pipe':
      drain=subprocess.Popen(['dd','of=/dev/null','bs=1M','status=none'],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,env=env,preexec_fn=lambda:os.sched_setaffinity(0,{8}));sink=drain.stdin
     else:fs=(tmp/'ordinary-output').open('wb');sink=fs
     with (tmp/'stderr').open('wb')as err:
      start=time.perf_counter_ns();c=subprocess.Popen(args(k,term),env=env,cwd=root,stdout=sink,stderr=err);sink.close()
      _,s,u=os.wait4(c.pid,0);c.returncode=os.waitstatus_to_exitcode(s);assert c.returncode==status
      if drain: assert drain.wait()==0
      wall=time.perf_counter_ns()-start
     assert not (tmp/'stderr').stat().st_size
     if fs:assert canon((tmp/'ordinary-output').read_bytes())==golden
     if i>=0:w.writerow([tag,mode,i+1,j+1,k,wall,u.ru_utime,u.ru_stime,u.ru_nvcsw,u.ru_nivcsw,status,len(ref.stdout),h,os.getloadavg()[0],time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())]);f.flush()
   print(tag,mode,len(ref.stdout),'bytes',flush=True)
