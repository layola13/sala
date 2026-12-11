"""Unscored file-stage attribution for the pinned sagrep product and fixed work-disk corpus."""
import argparse,csv,os,subprocess as sp,time,itertools,json,hashlib
from pathlib import Path as P
p=argparse.ArgumentParser();p.add_argument('--product',type=P,required=True);p.add_argument('--instrumented',type=P,required=True);p.add_argument('--fixtures',type=P,required=True);p.add_argument('--out',type=P,required=True);p.add_argument('--rounds',type=int,default=17);p.add_argument("--workers",default="1,8");a=p.parse_args();workers=list(map(int,a.workers.split(",")))
prod=a.product.resolve(strict=True);diag=a.instrumented.resolve(strict=True);root=a.fixtures.resolve()/'small';out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
os.sched_setaffinity(0,set(range(8)));env=dict(os.environ,LC_ALL='C');env.pop('SAGREP_LOCAL_STAGE_CLOCK',None)
args=['-r','-F','--','allocator','.'];expected=sp.run(['grep',*args],cwd=root,capture_output=True,check=True);canonical=lambda s:b'\n'.join(sorted(x.removeprefix(b'./')for x in s.split(b'\n')));h=hashlib.sha256(canonical(expected.stdout)).hexdigest()
assert not expected.stderr and len(expected.stdout)==69000 and h=='3c8de44399f1cbe56516712a877604c97ccc50844599a1a95d9ad102f86783af'
labels=['product','diag_off','diag_on'];guards=[]
for n in workers:
 for tag in labels:
  ev=dict(env,SAGREP_THREADS=str(n))
  if tag=='diag_on':ev['SAGREP_LOCAL_STAGE_CLOCK']='1'
  q=sp.run([prod if tag=='product'else diag,*args],env=ev,cwd=root,capture_output=True,check=True);assert canonical(q.stdout)==canonical(expected.stdout)
  assert bool(q.stderr)==(tag=='diag_on');guards.append({'workers':n,'arm':tag,'exit':q.returncode,'bytes':len(q.stdout),'sha':h})
(out/'checks.json').write_text(json.dumps(guards,indent=2)+'\n')
with (out/'runs.csv').open('w',newline='')as fr,(out/'events.csv').open('w',newline='')as fe:
 wr=csv.writer(fr,lineterminator='\n');we=csv.writer(fe,lineterminator='\n')
 wr.writerow('workers round order arm wall_ns user_s sys_s nvcsw nivcsw startup_ns producer_ns tail_join_ns clock_10000_ns load1'.split());we.writerow('workers round event calls sum_elapsed_ns units'.split())
 for n in workers:
  orders=list(itertools.permutations(labels))
  for i in range(-1,a.rounds):
   for j,tag in enumerate(orders[(i+n)%6],1):
    ev=dict(env,SAGREP_THREADS=str(n))
    if tag=='diag_on':ev['SAGREP_LOCAL_STAGE_CLOCK']='1'
    drain=sp.Popen(['dd','of=/dev/null','bs=1M','status=none'],stdin=sp.PIPE,stdout=sp.DEVNULL,stderr=sp.PIPE,preexec_fn=lambda:os.sched_setaffinity(0,{8}));log=out/'last-diagnostics.txt'
    with log.open('wb')as err:
     start=time.perf_counter_ns();child=sp.Popen([prod if tag=='product'else diag,*args],cwd=root,env=ev,stdout=drain.stdin,stderr=err);drain.stdin.close();_,status,u=os.wait4(child.pid,0);child.returncode=os.waitstatus_to_exitcode(status);assert child.returncode==0 and drain.wait()==0;wall=time.perf_counter_ns()-start
    lines=log.read_text().splitlines();events={};phase=[0]*4
    if tag=='diag_on':
     for line in lines:
      part=line.split()
      if part[0]=='EV':events[part[1]]=list(map(int,part[2:]))
      else:assert part[0]=='PH';phase=list(map(int,part[1:]))
     assert events['open_at'][0]+events['open_path'][0]==5000 and events['read_data'][2]==4433000 and events['read_eof'][0]==5000 and events['close_fd'][0]==5000 and not events['read_error'][0]
     if n==8:assert events['publish'][2]==69000
    else:assert not lines
    if i>=0:
     wr.writerow([n,i+1,j,tag,wall,u.ru_utime,u.ru_stime,u.ru_nvcsw,u.ru_nivcsw,*phase,os.getloadavg()[0]])
     for key,val in events.items():we.writerow([n,i+1,key,*val])
  print('completed',n,'workers',flush=True)
