#!/usr/bin/env python3
# sajq depth pricing round 4 (muse 54889): micro-boundaries + GT supplement.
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
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass

def build(n):
    return "reduce range(%d) as $i (0; [.])" % n

def main():
    for n in (4400, 4600, 4800):
        f = "def f: if .>0 then .-1|f else . end; %d|f" % n
        print(json.dumps({"cell": "deftail-micro-%d" % n, "gt": run(BJQ, f, "null"),
                          "llvm": run(SAJQ, f, "null"), "asm": run(SAJQ_ASM, f, "null")}), flush=True)
    for n in (120, 150, 180):
        f = "def f: if .>0 then .-1|f else . end; %d|f" % n
        print(json.dumps({"cell": "deftail-asm-%d" % n, "gt": run(BJQ, f, "null"),
                          "llvm": run(SAJQ, f, "null"), "asm": run(SAJQ_ASM, f, "null")}), flush=True)
    for n in (2600, 2800):
        print(json.dumps({"cell": "print-asm-%d" % n, "gt": run(BJQ, build(n), "null"),
                          "llvm": run(SAJQ, build(n), "null"), "asm": run(SAJQ_ASM, build(n), "null")}), flush=True)
    print(json.dumps({"cell": "eq-45000", "gt": run(BJQ, "[%s,%s]|.[0]==.[1]" % (build(45000), build(45000)), "null"),
                      "llvm": run(SAJQ, "[%s,%s]|.[0]==.[1]" % (build(45000), build(45000)), "null"),
                      "asm": run(SAJQ_ASM, "[%s,%s]|.[0]==.[1]" % (build(45000), build(45000)), "null")}), flush=True)
    print(json.dumps({"cell": "contains-70000", "gt": run(BJQ, "%s as $v|$v|contains($v)" % build(70000), "null"),
                      "llvm": run(SAJQ, "%s as $v|$v|contains($v)" % build(70000), "null"),
                      "asm": run(SAJQ_ASM, "%s as $v|$v|contains($v)" % build(70000), "null")}), flush=True)
    print(json.dumps({"cell": "pathchain-40000", "gt": run(BJQ, build(40000) + "|." + "[0]" * 40000, "null", 180),
                      "llvm": run(SAJQ, build(40000) + "|." + "[0]" * 40000, "null"),
                      "asm": run(SAJQ_ASM, build(40000) + "|." + "[0]" * 40000, "null")}), flush=True)
    # GT long-timeout supplement (180s) for cells GT timed out at 25s
    for name, f in (("walk2-10000", build(10000) + "|walk(.)|[..|select(type==\"number\")]|add"),
                    ("walk2-50000", build(50000) + "|walk(.)|[..|select(type==\"number\")]|add"),
                    ("recurse2-50000", build(50000) + "|[..|select(type==\"number\")]|length"),
                    ("recurse2-200000", build(200000) + "|[..|select(type==\"number\")]|length"),
                    ("pathchain-20000", build(20000) + "|." + "[0]" * 20000)):
        print(json.dumps({"cell": "gtlong-" + name, "gt": run(BJQ, f, "null", 180)}), flush=True)
    # Independent expectation check: compact print of nested-object build
    for n in (20000, 50000):
        exp = ('{"a":' * n + "0" + "}" * n + "\n").encode()
        print(json.dumps({"cell": "expect-printobj-%d" % n,
                          "exp_len": len(exp),
                          "exp_sha": hashlib.sha256(exp).hexdigest()[:16]}), flush=True)
    print("DONE", flush=True)

if __name__ == "__main__":
    main()
