import argparse,csv,itertools,os,subprocess as sp,time
from pathlib import Path as P
p=argparse.ArgumentParser();p.add_argument('--binary',type=P,required=True);p.add_argument('--root',type=P,required=True);p.add_argument('--out',type=P,required=True);p.add_argument('--offset',type=int,default=0);a=p.parse_args()
exe=a.binary.resolve(strict=True);root=a.root.resolve(strict=True);os.sched_setaffinity(0,{8});out=a.out.resolve();labels=['thread_a','thread_b','process'];orders=list(itertools.permutations(labels))
with out.open('x',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow('workers round order arm region_ns files bytes hits user_us sys_us voluntary involuntary min_worker_ns max_worker_ns full_ns utc load1'.split())
 for n,rounds in ((1,12),(8,36)):
  for i in range(-1,rounds):
   for j,tag in enumerate(orders[(i+a.offset)%6],1):
    start=time.perf_counter_ns();q=sp.run([exe,'processes'if tag=='process'else'threads',str(n),root],capture_output=True,timeout=20);full=time.perf_counter_ns()-start
    assert q.returncode==0 and not q.stderr,(tag,n,q.returncode,q.stderr[:120]);v=list(map(int,q.stdout.split()));assert v[1:4]==[5000,4433000,1000]
    if i>=0:w.writerow([n,i+1,j,tag,*v,full,time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),os.getloadavg()[0]]);f.flush()
  print('completed',n,'workers',rounds,'rounds',flush=True)
