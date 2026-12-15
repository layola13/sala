#!/usr/bin/env python3
# sajq depth pricing round 3 (muse 54889): resume after round-2 harness died
# on MAX_ARG_STRLEN at pathchain-50000. Long filters go through -f files.
import hashlib, json, os, subprocess, tempfile

BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
HERE = os.path.dirname(os.path.abspath(__file__))
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(HERE, "sajq"))
SAJQ_ASM = os.environ.get("SAJQ_ASM_BIN", os.path.join(HERE, "sajq-asm"))

def run(binpath, filt, inp, timeout=25):
    fd, path = tempfile.mkstemp(suffix=".jq")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(filt)
        p = subprocess.run([binpath, "-c", "-f", path], input=inp.encode(),
                           capture_output=True, timeout=timeout)
        rc = p.returncode
        return {"rc": rc, "sig": -rc if rc < 0 else 0, "out_len": len(p.stdout),
                "out_sha": hashlib.sha256(p.stdout).hexdigest()[:16],
                "err": p.stderr.decode(errors="replace").strip()[:160]}
    except subprocess.TimeoutExpired:
        return {"rc": "TIMEOUT", "sig": 0, "out_len": -1, "out_sha": "-", "err": "timeout"}
    except OSError as e:
        return {"rc": "OSERR", "sig": 0, "out_len": -1, "out_sha": "-", "err": str(e)[:120]}
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass

def norm_err(e):
    return e.replace("sajq:", "PROG:").replace("bjq:", "PROG:").replace("jq:", "PROG:")

def cell(name, filt, inp, timeout=25):
    g = run(BJQ, filt, inp, timeout)
    l = run(SAJQ, filt, inp, timeout)
    a = run(SAJQ_ASM, filt, inp, timeout)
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
    for n in (2000, 3000, 4000, 20000, 30000, 50000, 99999, 100000, 100001, 150000):
        cell("pathchain-%d" % n, build(n) + "|." + "[0]" * n, "null")
    for n in (100, 1000, 5000, 10000, 50000):
        cell("pathchainobj-%d" % n, buildobj(n) + "|.a" + ".a" * (n - 1), "null")
    for n in (1500, 2000, 2500, 3000, 3500, 60000, 70000, 80000, 90000):
        cell("print-fine-%d" % n, build(n), "null")
    for n in (200, 400, 600, 800, 1200, 1500, 2000, 2500, 3000, 4000):
        cell("deftail-fine-%d" % n, "def f: if .>0 then .-1|f else . end; %d|f" % n, "null")
    for n in (2000, 5000, 20000, 30000, 40000):
        cell("eq-fine-%d" % n, "[%s,%s]|.[0]==.[1]" % (build(n), build(n)), "null")
    for n in (2000, 5000, 20000, 60000, 80000):
        cell("contains-fine-%d" % n, "%s as $v|$v|contains($v)" % build(n), "null")
    for n in (2000, 3000, 4000, 4096, 4097, 5000):
        cell("walktry-%d" % n, "try (%s|walk(.)) catch ." % build(n), "null")
    for n in (2000, 3000):
        cell("tojson-fine-%d" % n, build(n) + "|tojson|length", "null")
    cell("print-obj-50000-long", buildobj(50000), "null", timeout=120)
    cell("print-obj-20000", buildobj(20000), "null")
    print("DONE", flush=True)

if __name__ == "__main__":
    main()
