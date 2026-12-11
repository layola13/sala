"""Owned-disk ordinary grep comparison. All timed stdout is really drained."""
import argparse,csv,hashlib,itertools,json,os,resource,shutil,statistics,subprocess,time
from pathlib import Path as P
pa=argparse.ArgumentParser();pa.add_argument('--old',type=P,required=True);pa.add_argument('--candidate',type=P);pa.add_argument('--bgrep',type=P,required=True);pa.add_argument('--fixtures',type=P,required=True);pa.add_argument('--out',type=P,required=True);pa.add_argument('--rounds',type=int,default=15);pa.add_argument('--cells',default='low,high,count,insensitive,recursive,small,list,files');pa.add_argument('--offset',type=int,default=0);a=pa.parse_args()
root=a.fixtures.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);td=out/'scratch';td.mkdir();home=out/'home';home.mkdir()
cpus=set(range(0,8));assert cpus <= os.sched_getaffinity(0) and 8 in os.sched_getaffinity(0)
os.sched_setaffinity(0,cpus)
env={k:v for k,v in os.environ.items() if not k.startswith(('RIPGREP_','BGREP_','SAGREP_'))};env.update(LC_ALL='C',HOME=str(home),TMPDIR=str(td))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();bins={'old':a.old.resolve(strict=True),'blood':a.bgrep.resolve(strict=True)};
if a.candidate:bins['candidate']=a.candidate.resolve(strict=True)
assert sha(bins['blood'])=='e1aa45f3da3e555dc3f527d966c91f3a3d182172fea065641beec6cd7240e8a7' and subprocess.check_output([bins['blood'],'--version'],env=env).split()[:2]==[b'bgrep',b'0.1.7']
keys=['low','high','count','insensitive','recursive','small','list','files'];desired=a.cells.split(',');assert len(set(desired))==len(desired) and set(desired)<=set(keys)
def command(k,c):
 f={'low':'low.txt','high':'high.txt','count':'high.txt','insensitive':'high.txt'}.get(c);rec=f is None
 opts=[] if k!='blood' or c=='files' else ['-F','--no-config','--no-unicode','--color=never','--no-heading']
 if rec:
  folder=root/('small' if c=='small' else 'src')
  if c=='files':return folder,[bins[k],'--files',*(['--hidden','--no-ignore','-j8']if k=='blood'else []),'--','.']
  return folder,[bins[k],*opts,*(['-l']if c=='list'else []),*(['--hidden','--no-ignore','--with-filename','-j','8']if k=='blood'else ['-r']),'--','allocator','.']
 return root,[bins[k],*opts,*({'count':['-c'],'insensitive':['-i']}.get(c,[])),'--','NEEDLE-XYZ'if c=='insensitive'else 'needle-xyz',f]
def affinity(cs):return lambda:os.sched_setaffinity(0,cs)
def canon(c,s):return b'\n'.join(sorted(l.removeprefix(b'./')for l in s.split(b'\n'))) if c in keys[4:]else s
ident={k:sha(v)for k,v in bins.items()};(out/'inputs.json').write_text(json.dumps({'bins':ident,'cpu':sorted(cpus),'drain_cpu':8,'fixtures':json.loads((root/'manifest.json').read_text()),'rounds':a.rounds,'cells':desired,'time':'start to final EOF/done'},indent=2)+'\n')
with (out/'rows.csv').open('w',newline='')as ff:
 w=csv.DictWriter(ff,lineterminator='\n',fieldnames='cell round order arm utc wall_ns user_s sys_s major_faults minor_faults load1 exit expected_stdout_bytes canonical_sha256'.split());w.writeheader()
 for cell in desired:
  gold=None;checkdir=out/'check';checkdir.mkdir(exist_ok=True)
  for tag in bins:
   cwd,cmd=command(tag,cell);q=subprocess.run(cmd,cwd=cwd,env=env,preexec_fn=affinity(cpus),capture_output=True,timeout=90)
   assert q.returncode==0 and q.stderr==b'',(cell,tag,q.returncode,q.stderr[:120]);h=hashlib.sha256(canon(cell,q.stdout)).hexdigest()
   if gold is None:gold=(len(q.stdout),h)
   else:assert h==gold[1],(cell,tag,h,gold)
  del q
  perms=(list(itertools.permutations(['old','blood','candidate']))if 'candidate'in bins else [('old','blood'),('blood','old')])
  for i in range(-1,a.rounds):
   order=perms[(i+keys.index(cell)+a.offset)%len(perms)]
   for j,tag in enumerate(order,1):
    cwd,cmd=command(tag,cell);drain=subprocess.Popen(['dd','of=/dev/null','bs=1M','status=none'],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,env=env,preexec_fn=affinity({8}))
    utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime());load=os.getloadavg()[0];start=time.perf_counter_ns()
    try:
     with (checkdir/'stderr.log').open('wb')as ef:child=subprocess.Popen(cmd,cwd=cwd,env=env,stdout=drain.stdin,stderr=ef);drain.stdin.close();_,status,u=os.wait4(child.pid,0);child.returncode=os.waitstatus_to_exitcode(status)
     assert drain.wait()==0 and child.returncode==0 and not (checkdir/'stderr.log').stat().st_size,(cell,tag,child.returncode)
     dt=time.perf_counter_ns()-start
    finally:
     if drain.poll()is None:drain.terminate();drain.wait()
    if i>=0:w.writerow(dict(cell=cell,round=i+1,order=j,arm=tag,utc=utc,wall_ns=dt,user_s=u.ru_utime,sys_s=u.ru_stime,major_faults=u.ru_majflt,minor_faults=u.ru_minflt,load1=load,exit=child.returncode,expected_stdout_bytes=gold[0],canonical_sha256=gold[1]));ff.flush()
  print('completed',cell,a.rounds,'rounds',flush=True)
