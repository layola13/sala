#!/usr/bin/env python3
"""sajq seg3 prep-6: phase split of remaining buf2/llvm gap.
Cells separate parse+eval (empty, length) from print (identity pretty/compact)
and serialize path (tostring). Gate: rc+stdout sha vs bjq first, then min-of-9.
Static census: call counts inside print_value body of buf2 sajq.sla.
"""
import hashlib, json, re, subprocess, time
BJQ="/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
LLVM="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq"
BUF2="/media/vdb/xiaohuoji-work/sajq-buf2-proto-53354/sajq-asm-buf2"
REPS=9
def ints(n): return json.dumps([123456+(i%1000) for i in range(n)]).encode()
INTS=ints(500000)
OBJS=json.dumps([{"a":i%100,"b":i%7} for i in range(220000)]).encode()
DEEP=json.dumps([{"n":{"n":{"n":[i%9,{"s":"y"*(i%20)}]}}} for i in range(120000)]).encode()
CELLS=[
 ("ints-empty",["empty"],INTS,"parse+eval-trivial"),
 ("ints-length",["length"],INTS,"parse+eval-length"),
 ("ints-id-pretty",["."],INTS,"parse+print-pretty"),
 ("ints-id-compact",["-c","."],INTS,"parse+print-compact"),
 ("ints-tostring-len",["tostring|length"],INTS,"parse+ser+len"),
 ("ints-map-empty",[".[]|empty"],INTS,"parse+eval-iterate"),
 ("ints-map-id",["-c",".[]"],INTS,"parse+eval-iterate+print"),
 ("objs-empty",["empty"],OBJS,"parse+eval-trivial"),
 ("objs-id-pretty",["."],OBJS,"parse+print-pretty"),
 ("objs-id-compact",["-c","."],OBJS,"parse+print-compact"),
 ("objs-keys-len",[".[]|keys|length"],OBJS,"parse+eval-keys"),
 ("deep-empty",["empty"],DEEP,"parse+eval-trivial"),
 ("deep-id-pretty",["."],DEEP,"parse+print-pretty"),
 ("deep-id-compact",["-c","."],DEEP,"parse+print-compact"),
 ("deep-recurse-num",["..|select(type==\"number\")"],DEEP,"parse+eval-recurse+print"),
]
def run(b,args,data):
 t0=time.perf_counter(); p=subprocess.run([b]+args,input=data,capture_output=True)
 return time.perf_counter()-t0,p.returncode,p.stdout
bins=[("bjq",BJQ),("llvm",LLVM),("buf2",BUF2)]
print("== phase cells: gate vs bjq, min-of-%d =="%REPS)
res={}
for name,args,data,phase in CELLS:
 ref=None; ok=True
 for bn,bp in bins:
  _,rc,out=run(bp,args,data); key=(rc,hashlib.sha256(out).hexdigest()[:12],len(out))
  if rc!=0: ok=False; print("  INVALID rc!=0 %s %s rc=%d"%(name,bn,rc))
  if ref is None: ref=key
  elif key!=ref: ok=False; print("  MISMATCH %s %s ref=%s got=%s"%(name,bn,ref,key))
 mins={bn:min(run(bp,args,data)[0] for _ in range(REPS)) for bn,bp in bins}
 res[name]=mins
 print("%-22s %-26s equal=%s bjq=%.4f llvm=%.4f buf2=%.4f buf2/llvm=%.2fx llvm/bjq=%.2fx"%(name,phase,ok,mins["bjq"],mins["llvm"],mins["buf2"],mins["buf2"]/mins["llvm"],mins["llvm"]/mins["bjq"]))
print("\n== derived phase costs (buf2, seconds) ==")
for base in ["ints","objs","deep"]:
 e=res[base+"-empty"]["buf2"]; p=res[base+"-id-pretty"]["buf2"]; c=res[base+"-id-compact"]["buf2"]
 el=res[base+"-empty"]["llvm"]; pl=res[base+"-id-pretty"]["llvm"]
 print("%s buf2: parse~empty=%.4f print-pretty~id-empty=%.4f print-compact~idc-empty=%.4f | llvm parse~%.4f print-pretty~%.4f | gap parse=%.2fx print=%.2fx"%(base,e,p-e,c-e,el,pl-el,e/el,(p-e)/(pl-el)))
print("ints eval-iterate buf2: map-empty-empty=%.4f map-id-map-empty=%.4f"%(res["ints-map-empty"]["buf2"]-res["ints-empty"]["buf2"],res["ints-map-id"]["buf2"]-res["ints-map-empty"]["buf2"]))
print("ints ser buf2: tostring-len-empty=%.4f (llvm %.4f)"%(res["ints-tostring-len"]["buf2"]-res["ints-empty"]["buf2"],res["ints-tostring-len"]["llvm"]-res["ints-empty"]["llvm"]))
print("\n== static census: print_value body call sites (buf2 sajq.sla) ==")
src=open("/media/vdb/xiaohuoji-work/sajq-buf2-proto-53354/sajq.sla").read().splitlines()
start=next(i for i,l in enumerate(src) if l.startswith("fn print_value"))
depth=0; end=start
for i in range(start,len(src)):
 depth+=src[i].count("{")-src[i].count("}")
 if i>start and depth<=0: end=i; break
body="\n".join(src[start:end+1])
print("print_value lines %d-%d (%d lines)"%(start+1,end+1,end-start+1))
for fn in ["node_get","ld64","st_get","st_set","childs_buf","pairs_buf","strs_buf","out_byte","out_bytes","out_fill","print_number","print_string","print_value","strs_byte","strs_len","LOAD64_AT","STORE64_AT"]:
 print("  %-14s %d"%(fn,len(re.findall(r"\b"+fn+r"\s*\(",body))))
