#!/usr/bin/env python3
# muse 56118 def explicit-stack probe: differential vs bjq GT, both backends.
# GT-first corpus: every cell is judged by bjq output/rc/stderr (normalized
# program name). Model answers only where GT is expected slow and the model
# is independently computable. Depths probe past the legacy slot65 cap 4096.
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
    g = run(BJQ, args, inp, 60)
    l = run(SAJQ, args, inp, 30)
    a = run(SAJQ_ASM, args, inp, 30)
    if tmp:
        os.unlink(tmp)
    def cls(x):
        if x["sig"]:
            return "CRASH sig%d" % x["sig"]
        if x["rc"] == "TIMEOUT":
            return "TIMEOUT"
        if g["sig"]:
            return "GT-CRASH-unjudged"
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

def main():
    # depth past legacy cap 4096 (false-rejection probes)
    cell("deftail-4097", "def f: if .>0 then .-1|f else . end; 4097|f", model=b"0\n")
    cell("deftail-5000", "def f: if .>0 then .-1|f else . end; 5000|f", model=b"0\n")
    cell("deftail-20000", "def f: if .>0 then .-1|f else . end; 20000|f", model=b"0\n")
    cell("deftail-100000", "def f: if .>0 then .-1|f else . end; 100000|f", model=b"0\n")
    cell("defnontail-5000", "def f: if .>0 then (.-1|f)+1 else 0 end; 5000|f", model=b"5000\n")
    cell("defnontail-20000", "def f: if .>0 then (.-1|f)+1 else 0 end; 20000|f", model=b"20000\n")
    cell("defmutual-20000", "def even: if .==0 then true else .-1|odd end; def odd: if .==0 then false else .-1|even end; 20000|even", model=b"true\n")
    cell("defparam-20000", "def f(g): if .>0 then .-1|f(g) else g end; 20000|f(7)", model=b"7\n")
    cell("defdollar-20000", "def f($x): if .>0 then .-1|f($x) else $x end; 20000|f(9)", model=b"9\n")
    cell("deftry-20000", "def f: if .>0 then try (.-1|f) catch . else . end; 20000|f", model=b"0\n")
    cell("defarr-5000", "def f: if .>0 then [.-1|f] else 0 end; 5000|f|tojson|length")
    cell("defobj-5000", "def f: if .>0 then {a:(.-1|f)} else 0 end; 5000|f|tojson|length")
    # parameter binding semantics (frame must resume param loop)
    cell("defdollar-multi", "def f($x): $x,$x; f((1,2))")
    cell("defdollar-multi-deep", "def f($x): if .>0 then .-1|f($x) else $x end; 20000|f((7,8))")
    cell("defparam-multi", "def f(g): g,g; f((1,2))")
    cell("defparam-multi-deep", "def f(g): if .>0 then .-1|f(g) else g end; 20000|f((3,4))")
    cell("defparam-two", "def f(g;h): g+h; f(1;2)")
    cell("defparam-two-deep", "def f(g;h): if .>0 then .-1|f(g;h) else g+h end; 20000|f(1;2)", model=b"3\n")
    cell("defparam-shadow", "def f($x): def g: $x; g; f(5)", model=b"5\n")
    cell("defclosure-capture", "def f(g): def h: g; h; f(9)", model=b"9\n")
    cell("defredefine", "def f: 1; def f: 2; f", model=b"2\n")
    cell("defnested-call", "def f: .+1; def g: f|f; 0|g", model=b"2\n")
    # generator / budget contexts (frame suspend-resume under limit/first)
    cell("def-gen-sum", "def f: if .>0 then (.-1|f),. else . end; 100|f|add")
    cell("def-limit-inf", "def f: ., (.+1|f); limit(3; 0|f)")
    cell("def-first-inf", "def f: ., (.+1|f); first(5|f)")
    cell("def-limit-deep", "def f: if .>0 then .-1|f else . end; limit(1; 20000|f)", model=b"0\n")
    cell("def-reduce-ctx", "def f: if .>0 then .-1|f else . end; reduce range(3) as $i (20000; f)", model=b"0\n")
    cell("def-collect-deep", "def f: if .>0 then .-1|f else . end; [20000|f]", model=b"[0]\n")
    # error semantics at depth (silent acceptance / mistranslation probes)
    cell("def-err-bottom", "def f: if .>0 then .-1|f else error end; try (20000|f) catch .")
    cell("def-err-mid", "def f: if .==10000 then error else .-1|f end; try (20000|f) catch .")
    cell("def-err-param-arg", "def f($x): $x; try f(error) catch .")
    cell("def-err-closure-arg", "def f(g): g; try f(error) catch .")
    cell("def-err-partial-gen", "def f: 1, error; try f catch .")
    cell("def-opt-err", "def f: error; (f)?")
    cell("def-alt-err", "def f: error; (f // 5)")
    cell("def-err-nontail", "def f: if .>0 then (.-1|f)+1 else error end; try (20000|f) catch .")
    # mixed spines: def depth x pipe spine at bottom
    cell("def20000-pipe20000", "def f: if .>0 then .-1|f else (1" + ("|.+1" * 20000) + ") end; 20000|f", model=b"20001\n")
    cell("defpipe20000-tail", "def f: if .>0 then (1" + ("|.+1" * 100) + ")|f else . end; 200|f")
    print(json.dumps({"DEF_PROBE_DONE": True, "fails": fails}), flush=True)
    return 1 if fails else 0

if __name__ == "__main__":
    raise SystemExit(main())
