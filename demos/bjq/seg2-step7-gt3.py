#!/usr/bin/env python3
"""sajq step7 (muse 53701) GT pin round3: rc precedence and output-error interplay."""
import subprocess, os, tempfile
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
D = tempfile.mkdtemp(prefix="sajq-step7-gt3.")
def wf(name, content, binary=False):
    p = os.path.join(D, name)
    with open(p, "wb" if binary else "w") as f: f.write(content)
    return p
F1 = wf("f1.jq", ".a + 1\n")
IN1 = wf("in1.json", '{"a": 10}\n')
INBAD = wf("inbad.json", '{bad\n')
MISSING = os.path.join(D, "nope.json")
def run(args, inp):
    try:
        p = subprocess.run([BJQ]+args, input=inp.encode() if isinstance(inp, str) else inp, capture_output=True, timeout=10)
        return p.returncode, p.stdout.decode("utf-8","replace"), p.stderr.decode("utf-8","replace")
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"
J = '{"a":1,"s":"hi","t":true,"f":false}'
CELLS = [
 ("fileerr-then-rterr-last", [".a", MISSING], "5\n"), ("rterr-then-fileerr", [".a", "-", MISSING], "5\n"),
 ("fileerr-e-false", ["-e", ".f", "-", MISSING], '{"f":false}\n'),
 ("fileerr-e-noout", ["-e", "empty", MISSING], ""), ("parseerr-fileerr", [".", INBAD, MISSING], ""),
 ("fileerr-parseerr", [".", MISSING, INBAD], ""), ("compileerr-missingfile", [".a +", MISSING], ""),
 ("badflag-compileerr", ["--badflag", ".a +"], "null"), ("partial-out-err", [".a, error"], '{"a":1}\n'),
 ("partial-out-err-multi", [".a, error"], '{"a":1}\n{"a":2}\n'),
 ("partial-out-err-e", ["-e", "false, error"], "null"), ("out-then-err-lastval", [".a, error"], '{"a":1}\n{"a":2}\n'),
 ("raw0-nul-second", ["--raw-output0", ".s, .x"], '{"s":"ok","x":"a\\u0000b"}'),
 ("raw0-nul-first", ["--raw-output0", ".x, .s"], '{"s":"ok","x":"a\\u0000b"}'),
 ("raw0-nul-e", ["-e", "--raw-output0", "."], '"a\\u0000b"'),
 ("raw0-nul-obj", ["--raw-output0", "."], '{"x":"a\\u0000b"}'),
 ("help-f-missing", ["-h", "-f", MISSING], ""), ("help-arg-missing", ["-h", "--arg", "x"], ""),
 ("ver-compileerr", ["-V", ".a +"], "null"), ("help-compileerr", ["-h", ".a +"], "null"),
 ("ver-missingfile", ["-V", ".", MISSING], ""), ("help-nofilter-file", ["-h", MISSING], ""),
 ("args-dashdash-filter", ["--args", "--", ".", "x"], "null"),
 ("args-dashdash-neg", ["--args", "--", "-c", "x"], "null"),
 ("n-f-missing", ["-n", "-f", MISSING], ""), ("s-bad-second-file", ["-s", ".", IN1, INBAD], ""),
 ("R-utf8-trunc", ["-R", "."], b"a\xe2\x82\n"), ("R-utf8-overlong", ["-R", "."], b"\xc0\xaf\n"),
 ("R-utf8-surrogate", ["-R", "."], b"\xed\xa0\x80\n"), ("R-utf8-two-bad", ["-R", "."], b"\xff\xfe\n"),
 ("named-order", ["--arg", "b", "1", "--arg", "a", "2", "$ARGS.named"], "null"),
 ("named-order-mixed", ["--argjson", "z", "1", "--arg", "a", "s", "--slurpfile", "m", IN1, "$ARGS.named | keys_unsorted"], "null"),
 ("e-raw0-noout", ["-e", "--raw-output0", "empty"], "null"),
 ("j-rterr-mid", ["-j", ".a"], '5\n{"a":1}\n'), ("s-dash-twice", ["-s", ".", "-", "-"], "7\n"),
 ("f-dash-file", ["-f", F1, "-"], '{"a": 3}\n'), ("args-jsonargs-pos-order", ["--jsonargs", "$ARGS.positional", "--", "3", "1"], "null"),
 ("compileerr-after-file", [".", IN1, ".a +"], ""), ("usageerr-after-file", [".", IN1, "--badflag"], ""),
 ("e-last-out-false-then-errval", ["-e", "."], "false\n5\n"), ("e-errval-then-false", ["-e", ".a"], '5\n{"a":false}\n'),
 ("rt-err-noout-then-ok-e", ["-e", ".a"], '5\n{"a":true}\n'),
 ("slurp-parse-mid-stdin", ["-s", "."], "1\n{bad\n2\n"), ("R-slurp-badutf", ["-Rs", "."], b"a\xffb\n"),
 ("argjson-trailing-ws2", ["--argjson", "x", "5\n", "$x"], "null"),
 ("arg-value-dash", ["--arg", "x", "--help", "$x"], "null"),
 ("args-value-dashdash", ["--args", "$ARGS.positional", "--", "--"], "null"),
 ("f-filter-dashdash", ["-f", F1, "--", "-"], '{"a": 3}\n'),
 ("n-args-nodashdash", ["-n", "--args", "$ARGS", "p1", "p2"], ""),
 ("e-with-s-rt-err", ["-e", "-s", ".a"], "5\n"), ("M-with-C", ["-M", "-C", "."], J),
 ("C-with-M", ["-C", "-M", "."], J), ("color-then-M", ["--color-output", "-M", "."], J),
 ("unbuffered-bad", ["--unbuffered=x", "."], J), ("from-file-eq-empty", ["--from-file="], "null"),
 ("arg-name-ARGS-pos", ["--args", "--arg", "ARGS", "hi", "$ARGS", "--", "p"], "null"),
 ("stdin-closed-n", ["-n", "1"], ""), ("s-R-file-missing", ["-Rs", ".", MISSING], ""),
 ("R-file-missing", ["-R", ".", MISSING], ""), ("e-file-missing-only", ["-e", ".", MISSING, IN1], ""),
 ("two-missing", [".", MISSING, MISSING], ""), ("parseerr-e-false-before", ["-e", "."], "false\n{bad\n"),
]
for name, args, inp in CELLS:
    b = run(args, inp)
    print("== %s args=%r in=%r" % (name, args, (inp[:50] if isinstance(inp, str) else inp[:50])))
    print("   rc=%s out=%r err=%r" % (b[0], b[1][:400], b[2][:300]))
