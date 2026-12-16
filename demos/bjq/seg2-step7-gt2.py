#!/usr/bin/env python3
"""sajq step7 (muse 53701) GT pin round2: exit-code precedence and option interplay."""
import subprocess, os, tempfile
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
D = tempfile.mkdtemp(prefix="sajq-step7-gt2.")
def wf(name, content, binary=False):
    p = os.path.join(D, name)
    mode = "wb" if binary else "w"
    with open(p, mode) as f: f.write(content)
    return p
F1 = wf("f1.jq", ".a + 1\n")
F2 = wf("f2.jq", ".a + 2\n")
IN1 = wf("in1.json", '{"a": 10}\n{"a": 20}\n')
IN2 = wf("in2.json", '5\n')
INERR = wf("inerr.json", '5\n{"a": 1}\n')
INBAD = wf("inbad.json", '{bad\n')
MISSING = os.path.join(D, "nope.json")
BADUTF = wf("badutf.txt", b"ok\xffbad\n", binary=True)
def run(args, inp):
    try:
        p = subprocess.run([BJQ]+args, input=inp.encode() if isinstance(inp, str) else inp, capture_output=True, timeout=10)
        return p.returncode, p.stdout.decode("utf-8","replace"), p.stderr.decode("utf-8","replace")
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"
J = '{"a":1,"s":"hi","t":true,"f":false}'
CELLS = [
 ("rt-err-first", [".a"], '5\n{"a":1}\n'), ("rt-err-last", [".a"], '{"a":1}\n5\n'),
 ("rt-err-all", [".a"], '5\n6\n'), ("rt-err-then-parse", [".a"], '5\n{bad\n{"a":1}\n'),
 ("parse-then-rt", [".a"], '{bad\n5\n'), ("rt-err-file1-file2", [".a", INERR, IN1], ""),
 ("parse-file2", [".", IN1, INBAD], ""), ("rt-err-missing-file", [".a", INERR, MISSING], ""),
 ("missing-then-rt", [".a", MISSING, INERR], ""), ("e-rt-err-mid", ["-e", ".a"], '5\n{"a":1}\n'),
 ("e-rt-err-lastfalse", ["-e", ".f"], '{"f":false}\n5\n'), ("e-parse-err", ["-e", "."], "true\n{bad\n"),
 ("e-missing-file", ["-e", ".", MISSING], ""), ("e-empty-stdin", ["-e", "."], ""),
 ("e-empty-file", ["-e", ".", wf("empty.json", "")], ""), ("e-slurp-false-elem", ["-e", "-s", "."], "false\n"),
 ("n-missing-file", ["-n", ".", MISSING], ""), ("n-args", ["-n", "--args", "$ARGS", "--", "p"], ""),
 ("n-dash-file", ["-n", ".", "-"], "5\n"), ("s-two-files", ["-s", ".", IN1, IN2], ""),
 ("s-file-stdin", ["-s", ".", IN2, "-"], "7\n"), ("R-two-files", ["-R", ".", wf("r1.txt", "a\nb"), wf("r2.txt", "c\n")], ""),
 ("Rs-two-files", ["-Rs", ".", wf("r1.txt", "a\nb"), wf("r2.txt", "c\n")], ""),
 ("s-missing-mid", ["-s", ".", IN2, MISSING, IN1], ""), ("dash-twice", [".", "-", "-"], "7\n"),
 ("S-esc-keys", ["-S", "-c", "."], '{"\\u0062":1,"a":2}'), ("S-numkeys", ["-S", "-c", "."], '{"10":1,"2":2,"1":3}'),
 ("S-dup-keys", ["-S", "-c", "."], '{"a":1,"a":2}'), ("dup-keys-plain", ["-c", "."], '{"a":1,"a":2}'),
 ("S-empty-key", ["-S", "-c", "."], '{"":1,"a":2}'), ("S-surrogate-key", ["-S", "-c", "."], '{"\\ud83d\\ude00":1,"z":2}'),
 ("j-then-raw0", ["-j", "--raw-output0", ".s"], J), ("raw0-then-j", ["--raw-output0", "-j", ".s"], J),
 ("r-then-raw0", ["-r", "--raw-output0", ".s"], J), ("raw0-then-r", ["--raw-output0", "-r", ".s"], J),
 ("j-string-nl", ["-j", "."], '"a\\nb"'), ("raw0-string-nul", ["--raw-output0", "."], '"a\\u0000b"'),
 ("r-string-nul", ["-r", "."], '"a\\u0000b"'),
 ("argjson-eq", ["--argjson=x", "5", "$x"], "null"), ("slurpfile-eq", ["--slurpfile=x", IN2, "$x"], "null"),
 ("rawfile-eq", ["--rawfile=x", IN2, "$x"], "null"), ("arg-eq-val", ["--arg", "x", "a=b", "$x"], "null"),
 ("arg-dash-name", ["--arg", "a-b", "hi", "$ARGS.named"], "null"),
 ("arg-dup-named", ["--arg", "x", "1", "--arg", "x", "2", "$ARGS.named"], "null"),
 ("argjson-dup", ["--argjson", "x", "1", "--argjson", "x", "2", "$x"], "null"),
 ("arg-ARGS-name", ["--arg", "ARGS", "hi", "$ARGS"], "null"),
 ("arg-then-argjson", ["--arg", "x", "s", "--argjson", "x", "5", "$x"], "null"),
 ("argjson-then-arg", ["--argjson", "x", "5", "--arg", "x", "s", "$x"], "null"),
 ("args-then-jsonargs", ["--args", "--jsonargs", "$ARGS.positional", "--", "1"], "null"),
 ("jsonargs-then-args", ["--jsonargs", "--args", "$ARGS.positional", "--", "1"], "null"),
 ("args-opt-after", ["--args", ".", "--arg", "x", "hi"], "null"),
 ("args-flag-after-pos", ["--args", "$ARGS.positional", "a", "-c"], "null"),
 ("args-file-then-opt", ["--args", "$ARGS.positional", "a", "--arg", "x", "hi", "b"], "null"),
 ("jsonargs-opt-after", ["--jsonargs", "$ARGS.positional", "--arg", "x", "hi"], "null"),
 ("dashdash-only", ["--"], "5\n"), ("dashdash-c-filter", ["--", "-c"], "null"),
 ("dash-filter", ["-"], "null"), ("dashdash-filter-file", ["--", ".", IN1], ""),
 ("f-twice", ["-f", F1, "-f", F2], '{"a": 5}'), ("f-with-n", ["-n", "-f", F1], ""),
 ("f-after-filter", [".a", "-f", F1], '{"a": 5}'), ("Rf-cluster", ["-Rf", F1], '{"a": 5}'),
 ("help-after-bad", ["--badflag", "-h"], ""), ("help-before-bad", ["-h", "--badflag"], ""),
 ("ver-then-help", ["-V", "-h"], ""), ("help-then-ver", ["-h", "-V"], ""),
 ("help-after-filter", [".", "-h"], "null"), ("ver-after-file", [".", IN1, "-V"], ""),
 ("badflag-after-filter", [".", "--badflag"], "null"), ("badflag-after-dashdash", [".", "--", "--badflag"], "null"),
 ("argjson-null", ["--argjson", "x", "null", "$x"], "null"),
 ("argjson-ws", ["--argjson", "x", " 5 ", "$x"], "null"),
 ("argjson-dupkeys", ["--argjson", "x", '{"a":1,"a":2}', "$x"], "null"),
 ("slurpfile-badutf", ["--slurpfile", "x", BADUTF, "$x"], "null"),
 ("rawfile-badutf", ["--rawfile", "x", BADUTF, "$x"], "null"),
 ("R-badutf", ["-R", "."], b"ok\xffbad\n"), ("plain-badutf", ["."], b'"\xff"\n'),
 ("e-slurp-empty", ["-e", "-s", "."], ""), ("s-rt-err", ["-s", ".a"], '{"a":1}\n'),
 ("n-e-no-output", ["-n", "-e", "empty"], ""), ("c-after-dashdash-file", [".", "--", "-c"], "null"),
 ("filter-is-file-path", [IN1], "null"), ("two-filters", [".a", ".b"], '{"a":1}'),
 ("arg-in-file-mode", ["--arg", "x", "hi", ".", IN1], ""),
 ("positional-then-file", ["--args", ".", "a", IN1], "null"),
 ("empty-filter-arg", [""], "null"), ("ws-filter-arg", ["  "], "null"),
 ("version-eq", ["--version=x"], ""), ("help-eq", ["--help=x"], ""),
 ("raw-output0-short", ["-0", "."], J), ("long-single-dash-r", ["-raw-output", ".s"], J),
 ("cluster-eS", ["-eS", "."], '{"b":false,"a":1}'), ("cluster-sR", ["-sR", "."], "a\nb\n"),
 ("n-with-s-file", ["-n", "-s", ".", IN1], ""), ("e-with-raw0", ["-e", "--raw-output0", ".f"], J),
 ("j-with-e", ["-j", "-e", ".f"], J), ("S-tojson", ["-S", "tojson"], '{"b":1,"a":2}'),
 ("S-keys-builtin", ["-S", "keys"], '{"b":1,"a":2}'), ("S-in-string-interp", ["-S", '"\\(.)"'], '{"b":1,"a":2}'),
 ("argjson-big", ["--argjson", "x", "123456789012345678901234567890", "$x"], "null"),
 ("arg-unicode-val", ["--arg", "x", "é", "$x"], "null"),
 ("args-dashdash-twice", ["--args", "$ARGS.positional", "--", "--", "a"], "null"),
 ("jsonargs-dashdash-twice", ["--jsonargs", "$ARGS.positional", "--", "--"], "null"),
 ("f-dir", ["-f", D], "null"), ("file-dir", [".", D], ""), ("slurpfile-dir", ["--slurpfile", "x", D, "$x"], "null"),
]
for name, args, inp in CELLS:
    b = run(args, inp)
    print("== %s args=%r in=%r" % (name, args, (inp[:50] if isinstance(inp, str) else inp[:50])))
    print("   rc=%s out=%r err=%r" % (b[0], b[1][:400], b[2][:300]))
