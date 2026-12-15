#!/usr/bin/env python3
# sajq depth-guard residual pricing (muse 54889): differential probes vs bjq GT.
# Cells record rc, stdout sha256+len, normalized stderr class, signal/timeout.
# No timing claims: boundaries and error classes only (load-independent).
import hashlib, json, os, subprocess, sys

BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
HERE = os.path.dirname(os.path.abspath(__file__))
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))
TIMEOUT = 25

def run(binpath, args, inp):
    try:
        p = subprocess.run([binpath] + args, input=inp.encode(),
                           capture_output=True, timeout=TIMEOUT)
        rc = p.returncode
        out = p.stdout
        err = p.stderr.decode(errors="replace")
        sig = -rc if rc < 0 else 0
        return {"rc": rc, "sig": sig, "out_len": len(out),
                "out_sha": hashlib.sha256(out).hexdigest()[:16],
                "err": err.strip()[:160]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sig": 0, "out_len": -1, "out_sha": "-", "err": "timeout"}

def norm_err(e):
    # strip program-name identity differences
    e = e.replace("sajq:", "PROG:").replace("bjq:", "PROG:")
    e = e.replace("jq:", "PROG:")
    return e

def cell(name, args, inp):
    g = run(BJQ, args, inp)
    l = run(SAJQ, args, inp)
    a = run(SAJQ_ASM, args, inp)
    def same(x):
        return (x["rc"] == g["rc"] and x["out_sha"] == g["out_sha"]
                and x["out_len"] == g["out_len"])
    def err_same(x):
        return norm_err(x["err"]) == norm_err(g["err"])
    cls = []
    for tag, x in (("llvm", l), ("asm", a)):
        if x["sig"]:
            cls.append(tag + ":CRASH sig" + str(x["sig"]))
        elif x["rc"] == "TIMEOUT":
            cls.append(tag + ":TIMEOUT")
        elif same(x) and err_same(x):
            cls.append(tag + ":MATCH")
        elif same(x):
            cls.append(tag + ":OUT-MATCH/ERR-DIFF")
        elif g["rc"] == 0 and x["rc"] != 0:
            cls.append(tag + ":FALSE-REJECT")
        elif g["rc"] != 0 and x["rc"] == 0:
            cls.append(tag + ":SILENT-ACCEPT")
        elif x["rc"] == 0 and g["rc"] == 0:
            cls.append(tag + ":OUT-DIFF")
        else:
            cls.append(tag + ":RC/ERR-DIFF")
    print(json.dumps({"cell": name, "class": cls, "gt": g, "llvm": l, "asm": a},
                     ensure_ascii=False), flush=True)

def arr_input(d):
    return "[" * d + "1" + "]" * d

def obj_input(d):
    return '{"a":' * d + "1" + "}" * d

def build(n):
    return "reduce range(%d) as $i (0; [.])" % n

def main():
    # Parse-depth family: GT pin at bjq 128 container cap
    for d in (120, 127, 128, 129, 130, 200, 1000):
        cell("parse-arr-%d" % d, ["-c", "."], arr_input(d))
    for d in (127, 128, 129, 200):
        cell("parse-obj-%d" % d, ["-c", "."], obj_input(d))
    cell("parse-arr-129-pretty", ["."], arr_input(129))

    # Constructed-depth families (input null)
    sweep = (100, 1000, 4000, 4095, 4096, 4097, 5000, 10000, 50000, 100000, 200000)
    for n in sweep:
        cell("print-%d" % n, ["-c", build(n)], "null")
    for n in sweep:
        cell("tojson-len-%d" % n, ["-c", build(n) + "|tojson|length"], "null")
    for n in (100, 1000, 10000, 50000):
        cell("tojson-%d" % n, ["-c", build(n) + "|tojson"], "null")
    for n in sweep:
        cell("walk-%d" % n, ["-c", build(n) + "|walk(.)|[..|numbers]|add"], "null")
    for n in sweep:
        cell("paths-len-%d" % n, ["-c", build(n) + "|[paths]|length"], "null")
    for n in sweep:
        cell("getpath-%d" % n, ["-c", build(n) + "|getpath([range(%d)|0])" % n], "null")
    for n in sweep:
        cell("recurse-%d" % n, ["-c", build(n) + "|[..|numbers]|length"], "null")
    for n in (100, 1000, 10000, 50000, 100000):
        cell("eq-%d" % n, ["-c", "[%s,%s]|.[0]==.[1]" % (build(n), build(n))], "null")
    for n in (100, 1000, 10000, 50000, 100000):
        cell("contains-%d" % n, ["-c", "%s as $v|$v|contains($v)" % build(n)], "null")

    # def-call depth family (slot65 cap 5000 in sajq)
    for n in (100, 1000, 4999, 5000, 5001, 10000, 100000):
        cell("deftail-%d" % n, ["-c", "def f: if .>0 then .-1|f else . end; %d|f" % n], "null")
    for n in (100, 1000, 4999, 5000, 5001, 10000):
        cell("defnontail-%d" % n, ["-c", "def f: if .>0 then (.-1|f)+1 else 0 end; %d|f" % n], "null")

    # Query-depth family (bjq cap 64)
    for d in (63, 64, 65, 100):
        cell("qparen-%d" % d, ["-c", "(" * d + "1" + ")" * d], "null")
    for d in (63, 64, 65, 100):
        cell("qarr-%d" % d, ["-c", "[" * d + "1" + "]" * d], "null")
    for d in (63, 64, 65, 100):
        cell("qneg-%d" % d, ["-c", "(-" * d + "1" + ")" * d], "null")

    # Error-surface probes: deep value under try/opt, partial output discipline
    cell("walk-try-5000", ["-c", "try (%s|walk(.)) catch ." % build(5000)], "null")
    cell("walk-opt-5000", ["-c", "(%s|walk(.))?|1" % build(5000)], "null")
    cell("print-obj-5000", ["-c", "reduce range(5000) as $i (0; {a:.})"], "null")
    cell("print-obj-50000", ["-c", "reduce range(50000) as $i (0; {a:.})"], "null")
    cell("sort-deep-10000", ["-c", "%s|sort|..|numbers" % build(10000)], "null")
    cell("tostring-deep-10000", ["-c", "%s|tostring|length" % build(10000)], "null")
    print("DONE", flush=True)

if __name__ == "__main__":
    main()
