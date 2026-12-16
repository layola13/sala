#!/usr/bin/env python3
# muse 56118 pipe-spine explicit-stack probe: differential vs bjq GT, both backends.
import hashlib, json, os, subprocess, tempfile

BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
HERE = os.path.dirname(os.path.abspath(__file__))
SAJQ = os.path.join(HERE, "sajq")
SAJQ_ASM = os.path.join(HERE, "sajq-asm")

def run(binpath, args, inp, timeout):
    try:
        p = subprocess.run([binpath] + args, input=inp.encode(), capture_output=True, timeout=timeout)
        rc = p.returncode
        return {"rc": rc, "sig": -rc if rc < 0 else 0, "out_len": len(p.stdout),
                "out_sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "out_head": p.stdout[:80].decode(errors="replace"),
                "err": p.stderr.decode(errors="replace").strip()[:200]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sig": 0, "out_len": -1, "out_sha": "-", "out_head": "", "err": "timeout"}

def norm(e):
    for p in ("sajq:", "bjq:", "jq:"):
        e = e.replace(p, "PROG:")
    return e

fails = []

def cell(name, filt, inp="null", model=None):
    args = ["-c", filt]
    tmp = None
    if len(filt) > 60000:
        fd, tmp = tempfile.mkstemp(suffix=".jq")
        os.write(fd, filt.encode()); os.close(fd)
        args = ["-c", "-f", tmp]
    g = run(BJQ, args, inp, 90)
    l = run(SAJQ, args, inp, 30)
    a = run(SAJQ_ASM, args, inp, 30)
    if tmp:
        os.unlink(tmp)
    def cls(x):
        if x["sig"]:
            return "CRASH sig%d" % x["sig"]
        if x["rc"] == "TIMEOUT":
            return "TIMEOUT"
        if g["rc"] == "TIMEOUT":
            if model is not None:
                sha = hashlib.sha256(model).hexdigest()[:16]
                if x["rc"] == 0 and x["out_sha"] == sha and x["out_len"] == len(model):
                    return "MODEL-MATCH"
                return "DIFF-vs-model rc=%s out=%s" % (x["rc"], x["out_head"][:40])
            return "GT-SLOW-unjudged"
        if x["rc"] == g["rc"] and x["out_sha"] == g["out_sha"] and x["out_len"] == g["out_len"] and norm(x["err"]) == norm(g["err"]):
            return "MATCH"
        return "DIFF rc=%s/%s out=%s err=%s" % (x["rc"], g["rc"], x["out_head"][:40], x["err"][:60])
    cl, ca = cls(l), cls(a)
    ok = cl in ("MATCH", "MODEL-MATCH") and ca in ("MATCH", "MODEL-MATCH")
    if not ok:
        fails.append(name)
    print(json.dumps({"cell": name, "llvm": cl, "asm": ca, "ok": ok,
                      "gt_rc": g["rc"], "gt_out": g["out_head"][:50]}, ensure_ascii=False), flush=True)

def chain(n, step="(.+1)"):
    return "0" + ("|" + step) * n

def main():
    for n in (100, 5000, 20000, 50000):
        cell("nest-pipe-%d" % n, chain(n), model=("%d\n" % n).encode())
    cell("pipe-gen-5000", "range(3)" + "|(.+1)" * 5000 + "|add")
    cell("pipe-gen-noadd-5000", "range(3)" + "|(.+1)" * 5000)
    cell("pipe-multi-5000", chain(5000, "(.,.+1)") + "|[limit(3;.[])]|add")
    for n in (12, 16, 20):
        cell("pipe-multi-%d" % n, chain(n, "(.,.+1)") + "|[limit(3;.[])]|add")
    cell("pipe-err-mid-5000", "0" + "|(.+1)" * 2500 + "|error" + "|(.+1)" * 2500)
    cell("pipe-err-try-5000", "try (" + chain(5000) + "|error) catch .")
    cell("pipe-empty-lhs", "empty|(.+1)" * 1 + "|(.+1)" * 5000)
    cell("pipe-rhs-err-partial", "[1,2,3][]|(.+1)" + "|(if .==3 then error else . end)")
    cell("pipe-comma-rhs", "1|(.+1,.+2)|(.+10)")
    cell("pipe-as-bind", "5 as $x|($x+1)|(.+1)" * 100)
    cell("pipe-limit-chunked", "limit(5; range(1000000)|(.+1)" + "|(.+1)" * 5000 + ")")
    cell("pipe-limit-spine", "limit(3; 0" + "|(.+1)" * 20000 + ",7)")
    cell("pipe-in-def", "def f: " + chain(5000) + "; f")
    cell("pipe-def4000", "def r: if .==0 then 0 else .-1|r end; 4000|r|(.+1)" * 1 + "|(.)" * 2000)
    cell("pipe-obj-chain", "{a:0}" + "|(.a+=1)" * 2000 + "|.a")
    cell("pipe-seg-mix", "[0]" + "|(.[0]+=1)" * 100 + "|.[0]" + "|(.+1)" * 5000)
    cell("pipe-walk-mix", "[1,[2]]|walk(.)|(.+1)" * 1 + "|length")
    cell("pipe-basic", "1|(.+1)|(.*10)")
    cell("pipe-try-lhs-err", "(try error catch 3)|(.+1)" * 100)
    cell("pipe-nested-paren", "((1|(.+1))|(.+1))|(.+1)" * 1000)
    print(json.dumps({"PIPE_PROBE_DONE": True, "fails": fails}, ensure_ascii=False), flush=True)

if __name__ == "__main__":
    main()
