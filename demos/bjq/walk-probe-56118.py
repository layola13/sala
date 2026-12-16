#!/usr/bin/env python3
# muse 56118 walk explicit-stack probe: differential vs bjq GT, both backends.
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

def build(n):
    return "reduce range(%d) as $i (0; [.])" % n

def buildobj(n):
    return "reduce range(%d) as $i (0; {a:.})" % n

def main():
    for n in (100, 5000, 9000, 20000):
        cell("walk-%d" % n, build(n) + "|walk(.)|tojson|length", model=("%d\n" % (2 * n + 1)).encode())
    cell("walk-obj-9000", buildobj(9000) + "|walk(.)|tojson|length", model=b"54001\n")
    cell("walk-obj-2000", buildobj(2000) + "|walk(.)|tojson|length")
    cell("walkadd-9000", build(9000) + "|walk(if type==\"number\" then .+1 else . end)|[..|select(type==\"number\")]|add", model=b"1\n")
    cell("walk-try-9000", "try (%s|walk(.)) catch ." % build(9000), model=(("[" * 9000 + "0" + "]" * 9000 + "\n").encode()))
    # order / rebuild semantics (mistranslation probes)
    cell("walk-basic", "[1,[2,3],{a:4}]|walk(if type==\"number\" then .+10 else . end)")
    cell("walk-obj-basic", "{a:1,b:{c:2},d:[3]}|walk(if type==\"number\" then .*2 else . end)")
    cell("walk-multi-out", "[1,2]|walk(if type==\"number\" then .,.*10 else . end)")
    cell("walk-obj-multi", "{a:1,b:2}|walk(if type==\"number\" then .,.*10 else . end)")
    cell("walk-empty-out", "[1,2,3]|walk(if type==\"number\" and .==2 then empty else . end)")
    cell("walk-obj-multi3", "{a:1}|walk(if type==\"number\" then .,.*10,.*100 else . end)")
    cell("walk-obj-nested-multi", "{a:{b:1}}|walk(if type==\"number\" then .,.*10 else . end)")
    cell("walk-obj-empty", "{a:1,b:2,c:3}|walk(if type==\"number\" and .==2 then empty else . end)")
    cell("walk-strings", "[\"a\",[\"b\"]]|walk(if type==\"string\" then .+\"x\" else . end)")
    cell("walk-scalar", "5|walk(.+1)")
    cell("walk-null", "null|walk(.)")
    cell("walk-empty-arr", "[]|walk(.+1)")
    cell("walk-empty-obj", "{}|walk(.+1)")
    cell("walk-nested-walk", "[[1],[2]]|walk(walk(if type==\"number\" then .+1 else . end))")
    cell("walk-wide", "[range(500)]|walk(if type==\"number\" then .+1 else . end)|add")
    cell("walk-wide-obj", "[range(200)]|map({a:.})|walk(if type==\"number\" then .+1 else . end)|map(.a)|add")
    # error semantics (silent-acceptance probes)
    cell("walk-err-leaf", "[1,[2]]|walk(if .==2 then error else . end)")
    cell("walk-err-deep", build(9000) + "|walk(if type==\"number\" then error else . end)")
    cell("walk-err-obj", "{a:{b:1}}|walk(if .==1 then error else . end)")
    cell("walk-err-try", "try ([1,[2]]|walk(if .==2 then error else . end)) catch .")
    cell("walk-err-partial", "[1,2]|walk(if type==\"number\" then (.,error) else . end)")
    cell("walk-defctx", "def g: %s|walk(.)|tojson|length; 30|g" % build(9000), model=b"18001\n")
    cell("walk-in-defrec", "def f: if .>0 then .-1|f else (%s|walk(.)|tojson|length) end; 4000|f" % build(9000), model=b"18001\n")
    cell("walk-segctx", "[[1,2],[3]]|walk(if type==\"array\" then .[0] else . end)")
    print(json.dumps({"WALK_PROBE_DONE": True, "fails": fails}), flush=True)
    return 1 if fails else 0

if __name__ == "__main__":
    raise SystemExit(main())
