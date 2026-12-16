#!/usr/bin/env python3
"""sajq step7 (muse 53701) GT pin round4: validation precedence."""
import subprocess, os, tempfile
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
D = tempfile.mkdtemp(prefix="sajq-step7-gt4.")
def wf(name, content):
    p = os.path.join(D, name)
    with open(p, "w") as f: f.write(content)
    return p
F1 = wf("f1.jq", ".a + 1\n")
MISSING = os.path.join(D, "nope.json")
def run(args, inp):
    try:
        p = subprocess.run([BJQ]+args, input=inp.encode(), capture_output=True, timeout=10)
        return p.returncode, p.stdout.decode("utf-8","replace"), p.stderr.decode("utf-8","replace")
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"
CELLS = [
 ("argjson-bad-compileerr", ["--argjson", "x", "{bad", ".a +"], "null"),
 ("slurpfile-missing-compileerr", ["--slurpfile", "x", MISSING, ".a +"], "null"),
 ("rawfile-missing-compileerr", ["--rawfile", "x", MISSING, ".a +"], "null"),
 ("jsonargs-bad-compileerr", ["--jsonargs", ".a +", "--", "{bad"], "null"),
 ("f-missing-first-twice", ["-f", MISSING, "-f", F1], '{"a": 5}'),
 ("f-missing-second-twice", ["-f", F1, "-f", MISSING], '{"a": 5}'),
 ("help-argjson-bad", ["-h", "--argjson", "x", "{bad"], ""),
 ("ver-argjson-bad", ["-V", "--argjson", "x", "{bad"], ""),
 ("help-slurpfile-missing", ["-h", "--slurpfile", "x", MISSING], ""),
 ("raw0-nul-next-value", ["--raw-output0", "."], '"a\\u0000b"\n"ok"\n'),
 ("raw0-nul-multi-out-next", ["--raw-output0", ".x, .s"], '{"s":"ok","x":"a\\u0000b"}\n{"s":"two","x":"y"}\n'),
 ("e-raw0-nul-then-ok", ["-e", "--raw-output0", "."], '"a\\u0000b"\n"ok"\n'),
 ("argjson-bad-help-after", ["--argjson", "x", "{bad", "-h"], ""),
 ("compileerr-slurpfile-badjson", ["--slurpfile", "x", wf("sbad.json", "{bad\n"), ".a +"], "null"),
 ("n-argjson-bad", ["-n", "--argjson", "x", "{bad", "."], ""),
 ("args-jsonargs-bad-late", ["--args", "--jsonargs", ".", "--", "1", "{bad"], "null"),
 ("f-badfilter-slurpfile-missing", ["-f", wf("fbad.jq", ".a +\n"), "--slurpfile", "x", MISSING], "null"),
 ("ver-f-missing", ["-V", "-f", MISSING], ""), ("help-jsonargs-bad", ["-h", "--jsonargs", ".", "--", "{bad"], ""),
 ("e-fileerr-parseerr", ["-e", ".", MISSING, wf("inbad.json", "{bad\n")], ""),
 ("rt-err-slurpfile-val", ["--slurpfile", "x", wf("s1.json", "5\n"), ".a"], "5\n"),
]
for name, args, inp in CELLS:
    b = run(args, inp)
    print("== %s args=%r in=%r" % (name, args, inp[:50]))
    print("   rc=%s out=%r err=%r" % (b[0], b[1][:300], b[2][:300]))
