import hashlib, pathlib
P="/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq.sla"
s=open(P).read()
old="""            if list_len(st, 2) > femark {
                let first: u64 = list_get(st, 2, femark);
                list_set_len(st, 2, femark);
                if list_push(st, 2, first) == 0 || list_push(st, 1, fchild) == 0 {"""
new="""            if list_len(st, 2) > femark {
                // bjq walk object semantics (muse 56118 probe): a child
                // walk producing multiple outputs keeps the LAST one
                // (bjq map_values keeps the first; bjq walk differs).
                let first: u64 = list_get(st, 2, list_len(st, 2) - 1);
                list_set_len(st, 2, femark);
                if list_push(st, 2, first) == 0 || list_push(st, 1, fchild) == 0 {"""
assert old in s
s=s.replace(old,new)
open(P,"w").write(s)
print("walk lastfix md5", hashlib.md5(s.encode()).hexdigest())
p=pathlib.Path("/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/walk-probe-56118.py"); t=p.read_text()
t=t.replace('cell("walkadd-9000", build(9000) + "|walk(if type==\\"number\\" then .+1 else . end)|[..|select(type==\\"number\\")]|add")','cell("walkadd-9000", build(9000) + "|walk(if type==\\"number\\" then .+1 else . end)|[..|select(type==\\"number\\")]|add", model=b"1\\n")')
t=t.replace('cell("walk-obj-empty"','cell("walk-obj-multi3", "{a:1}|walk(if type==\\"number\\" then .,.*10,.*100 else . end)")\n    cell("walk-obj-nested-multi", "{a:{b:1}}|walk(if type==\\"number\\" then .,.*10 else . end)")\n    cell("walk-obj-empty"')
p.write_text(t); print("probe fixed")
