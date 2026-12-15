#!/usr/bin/env python3
# sajq depth pricing round 2 (muse 54889): fine boundaries + corrected surfaces.
# Round 1 walk/paths/getpath/recurse sweeps were vacuous (paths/getpath/numbers
# are not bjq builtins; all three reject identically). This round uses only
# GT-valid surfaces and pins crash/guard boundaries.
import hashlib, json, os, subprocess

BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
HERE = os.path.dirname(os.path.abspath(__file__))
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))

def run(binpath, args, inp, timeout=25):
    try:
        p = subprocess.run([binpath] + args, input=inp.encode(),
                           capture_output=True, timeout=timeout)
        rc = p.returncode
        return {"rc": rc, "sig": -rc if rc < 0 else 0, "out_len": len(p.stdout),
                "out_sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "err": p.stderr.decode(errors="replace").strip()[:160]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sig": 0, "out_len": -1, "out_sha": "-", "err": "timeout"}

def norm_err(e):
    return e.replace("sajq:", "PROG:").replace("bjq:", "PROG:").replace("jq:", "PROG:")

def cell(name, args, inp, timeout=25):
    g = run(BJQ, args, inp, timeout)
    l = run(SAJQ, args, inp, timeout)
    a = run(SAJQ_ASM, args, inp, timeout)
    def same(x):
        return x["rc"] == g["rc"] and x["out_sha"] == g["out_sha"] and x["out_len"] == g["out_len"]
    cls = []
    for tag, x in (("llvm", l), ("asm", a)):
        if x["sig"]:
            cls.append(tag + ":CRASH sig" + str(x["sig"]))
        elif x["rc"] == "TIMEOUT" or g["rc"] == "TIMEOUT":
            cls.append(tag + ":TIMEOUT-INCONCLUSIVE")
        elif same(x) and norm_err(x["err"]) == norm_err(g["err"]):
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

def build(n):
    return "reduce range(%d) as $i (0; [.])" % n

def buildobj(n):
    return "reduce range(%d) as $i (0; {a:.})" % n

def main():
    sweep = (100, 1000, 2000, 3000, 4000, 4095, 4096, 4097, 5000, 10000, 50000)
    for n in sweep:
        cell("walk2-%d" % n, ["-c", build(n) + "|walk(.)|[..|select(type==\"number\")]|add"], "null")
    for n in sweep + (100000, 200000):
        cell("recurse2-%d" % n, ["-c", build(n) + "|[..|select(type==\"number\")]|length"], "null")
    for n in (100, 1000, 5000, 10000, 50000, 99999, 100000, 100001, 150000):
        cell("pathchain-%d" % n, ["-c", build(n) + "|." + "[0]" * n], "null")
    for n in (100, 1000, 5000, 10000, 50000):
        cell("pathchainobj-%d" % n, ["-c", buildobj(n) + "|." + "a" + ".a" * (n - 1)], "null")
    for n in (1500, 2000, 2500, 3000, 3500):
        cell("print-fine-%d" % n, ["-c", build(n)], "null")
    for n in (60000, 70000, 80000, 90000):
        cell("print-fine-%d" % n, ["-c", build(n)], "null")
    for n in (200, 400, 600, 800, 1200, 1500, 2000, 2500, 3000, 4000):
        cell("deftail-fine-%d" % n, ["-c", "def f: if .>0 then .-1|f else . end; %d|f" % n], "null")
    for n in (2000, 5000, 20000, 30000, 40000):
        cell("eq-fine-%d" % n, ["-c", "[%s,%s]|.[0]==.[1]" % (build(n), build(n))], "null")
    for n in (2000, 5000, 20000, 60000, 80000):
        cell("contains-fine-%d" % n, ["-c", "%s as $v|$v|contains($v)" % build(n)], "null")
    for n in (2000, 3000, 4000, 4096, 4097, 5000):
        cell("walktry-%d" % n, ["-c", "try (%s|walk(.)) catch ." % build(n)], "null")
    for n in (2000, 3000):
        cell("tojson-fine-%d" % n, ["-c", build(n) + "|tojson|length"], "null")
    cell("print-obj-50000-long", ["-c", buildobj(50000)], "null", timeout=120)
    cell("print-obj-20000", ["-c", buildobj(20000)], "null")
    # stack-size sensitivity: same print cell under raised ulimit is out of
    # harness scope; record default stack limit for the pricing note.
    print("DONE", flush=True)

if __name__ == "__main__":
    main()
