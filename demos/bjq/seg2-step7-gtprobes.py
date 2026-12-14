#!/usr/bin/env python3
"""sajq step7 (muse 53701) GT pin round1: bjq CLI flags surface."""
import subprocess, os, tempfile
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
D = tempfile.mkdtemp(prefix="sajq-step7-gt.")
def wf(name, content):
    p = os.path.join(D, name)
    with open(p, "w", encoding="utf-8") as f: f.write(content)
    return p
F1 = wf("f1.jq", ".a + 1\n")
F2 = wf("f2.jq", "def g: . * 2;\ng\n")
FBAD = wf("fbad.jq", ".a +\n")
S1 = wf("s1.json", '{"k": 1}\n[2, 3]\n')
S2 = wf("s2.txt", "hello\nworld")
IN1 = wf("in1.json", '{"a": 10}\n{"a": 20}\n')
IN2 = wf("in2.json", '5\n')
MISSING = os.path.join(D, "nope.json")
def run(args, inp):
    try:
        p = subprocess.run([BJQ]+args, input=inp.encode(), capture_output=True, timeout=10)
        return p.returncode, p.stdout.decode("utf-8","replace"), p.stderr.decode("utf-8","replace")
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"
J = '{"a":1,"b":[1,2,3],"s":"Hello World","n":null,"t":true,"f":false}'
ND = '{"v":1}\n{"v":2}\n'
CELLS = [
 ("j-basic", ["-j", ".s"], J), ("j-num", ["-j", ".a"], J), ("j-multi", ["-j", ".s, .s"], J),
 ("j-arr", ["-j", ".b"], J), ("j-null", ["-j", ".n"], J), ("j-mixed", ["-j", ".s, .a, .s"], J),
 ("j-long", ["--join-output", ".s"], J), ("j-with-c", ["-j", "-c", ".b"], J),
 ("raw0-basic", ["--raw-output0", ".s"], J), ("raw0-num", ["--raw-output0", ".a"], J),
 ("raw0-multi", ["--raw-output0", ".s, .a"], J), ("raw0-obj", ["--raw-output0", "."], J),
 ("r-num", ["-r", ".a"], J), ("r-obj", ["-r", "."], J), ("r-multi", ["-r", ".s, .a"], J),
 ("S-basic", ["-S", "."], '{"b":1,"a":2}'), ("S-nested", ["-S", "."], '{"z":{"y":1,"x":2},"a":[{"d":1,"c":2}]}'),
 ("S-compact", ["-S", "-c", "."], '{"b":1,"a":2}'), ("S-long", ["--sort-keys", "."], '{"b":1,"a":2}'),
 ("S-case", ["-S", "-c", "."], '{"B":1,"a":2,"A":3}'), ("S-unicode", ["-S", "-c", "."], '{"é":1,"e":2}'),
 ("s-basic", ["-s", "length"], ND), ("s-empty", ["-s", "."], ""), ("s-one", ["-s", "."], "5"),
 ("s-ws", ["-s", "."], "  \n "), ("s-long", ["--slurp", "."], ND), ("s-multi-out", ["-s", ".[]"], ND),
 ("R-basic", ["-R", "."], "hello\nworld\n"), ("R-notrail", ["-R", "."], "hello\nworld"),
 ("R-empty", ["-R", "."], ""), ("R-blanklines", ["-R", "."], "a\n\nb\n"), ("R-crlf", ["-R", "."], "a\r\nb\r\n"),
 ("R-len", ["-R", "length"], "ab\ncde\n"), ("Rs-basic", ["-R", "-s", "."], "hello\nworld\n"),
 ("Rs-empty", ["-R", "-s", "."], ""), ("Rs-notrail", ["-Rs", "."], "abc"),
 ("R-long", ["--raw-input", "."], "x\n"), ("R-jsonlike", ["-R", "."], '{"a":1}\n'),
 ("n-basic", ["-n", "1 + 2"], ""), ("n-ignores-input", ["-n", "."], '{"a":1}\n'),
 ("n-with-file", ["-n", ".", IN1], ""), ("n-slurp", ["-n", "-s", "."], "5\n"),
 ("n-raw", ["-n", "-R", "."], "x\n"), ("n-long", ["--null-input", "42"], ""),
 ("n-multi", ["-n", "1, 2"], ""), ("n-empty-out", ["-n", "empty"], ""),
 ("e-true", ["-e", ".t"], J), ("e-false", ["-e", ".f"], J), ("e-null", ["-e", ".n"], J),
 ("e-num", ["-e", ".a"], J), ("e-zero", ["-e", "0"], J), ("e-empty-str", ["-e", '""'], J),
 ("e-no-output", ["-e", "empty"], J), ("e-last-false", ["-e", "true, false"], J),
 ("e-last-true", ["-e", "false, true"], J), ("e-multi-input", ["-e", "."], "true\nfalse\n"),
 ("e-runtime-err", ["-e", "error"], J), ("e-long", ["--exit-status", ".f"], J),
 ("e-arr-empty", ["-e", "[]"], J), ("e-obj", ["-e", "{}"], J),
 ("M-basic", ["-M", "."], J), ("M-long", ["--monochrome-output", "."], J),
 ("unbuffered", ["--unbuffered", "."], J),
 ("c-long", ["--compact-output", "."], J), ("r-long", ["--raw-output", ".s"], J),
 ("cluster-cr", ["-cr", ".s"], J), ("cluster-rcS", ["-rcS", "."], '{"b":1,"a":2}'),
 ("cluster-nR", ["-nR", "."], "x\n"), ("cluster-repeat", ["-c", "-c", "."], J),
 ("f-basic", ["-f", F1], '{"a": 5}'), ("f-def", ["-f", F2], "21"), ("f-long", ["--from-file", F1], '{"a": 5}'),
 ("f-missing", ["-f", MISSING], "null"), ("f-badfilter", ["-f", FBAD], "null"),
 ("f-plus-filter", ["-f", F1, "."], '{"a": 5}'), ("f-missing-arg", ["-f"], "null"),
 ("f-with-file", ["-f", F1, IN1], ""), ("f-empty", ["-f", wf("fempty.jq", "")], "null"),
 ("f-ws-only", ["-f", wf("fws.jq", "  \n")], "null"),
 ("arg-basic", ["--arg", "x", "hi", "$x"], "null"), ("arg-type", ["--arg", "x", "5", "$x | type"], "null"),
 ("arg-ARGS", ["--arg", "x", "hi", "$ARGS"], "null"), ("arg-two", ["--arg", "x", "1", "--arg", "y", "2", "$x + $y"], "null"),
 ("arg-shadow", ["--arg", "x", "hi", "5 as $x | $x"], "null"), ("arg-missing-val", ["--arg", "x"], "null"),
 ("arg-missing-name", ["--arg"], "null"), ("arg-bad-name", ["--arg", "1x", "hi", "$ARGS"], "null"),
 ("arg-empty-name", ["--arg", "", "hi", "$ARGS"], "null"), ("arg-dup", ["--arg", "x", "1", "--arg", "x", "2", "$x"], "null"),
 ("argjson-basic", ["--argjson", "x", '{"k":1}', "$x.k"], "null"),
 ("argjson-num", ["--argjson", "x", "5", "$x + 1"], "null"),
 ("argjson-bad", ["--argjson", "x", "{bad", "$x"], "null"),
 ("argjson-empty", ["--argjson", "x", "", "$x"], "null"),
 ("argjson-trail", ["--argjson", "x", "5 6", "$x"], "null"),
 ("slurpfile-basic", ["--slurpfile", "x", S1, "$x"], "null"),
 ("slurpfile-missing", ["--slurpfile", "x", MISSING, "$x"], "null"),
 ("slurpfile-badjson", ["--slurpfile", "x", wf("sbad.json", "{bad\n"), "$x"], "null"),
 ("rawfile-basic", ["--rawfile", "x", S2, "$x"], "null"),
 ("rawfile-missing", ["--rawfile", "x", MISSING, "$x"], "null"),
 ("args-basic", ["--args", "$ARGS.positional", "--", "a", "b"], "null"),
 ("args-nodashdash", ["--args", "$ARGS.positional", "a", "b"], "null"),
 ("args-empty", ["--args", "$ARGS"], "null"),
 ("args-numlike", ["--args", "$ARGS.positional", "--", "1", "true"], "null"),
 ("args-ARGS-full", ["--arg", "x", "hi", "--args", "$ARGS", "--", "p"], "null"),
 ("args-after-filter-file", ["--args", ".", "--", IN1], "null"),
 ("jsonargs-basic", ["--jsonargs", "$ARGS.positional", "--", "1", '"s"'], "null"),
 ("jsonargs-bad", ["--jsonargs", "$ARGS.positional", "--", "{bad"], "null"),
 ("jsonargs-empty", ["--jsonargs", "$ARGS"], "null"),
 ("ARGS-default", ["$ARGS"], "null"), ("ARGS-named-default", ["$ARGS.named"], "null"),
 ("ARGS-pos-default", ["$ARGS.positional"], "null"),
 ("file-basic", [".a", IN1], ""), ("file-two", [".", IN1, IN2], ""),
 ("file-missing", [".", MISSING], ""), ("file-missing-mid", [".", IN2, MISSING, IN1], ""),
 ("file-dash", [".", "-"], "7\n"), ("file-dashdash-dash", [".", "--", "-"], "7\n"),
 ("dashdash-filter", ["--", "-5"], "null"), ("filter-neg", ["-5"], "null"),
 ("filter-dotdash", ["-.a"], '{"a": 3}'), ("no-filter", [], "null"),
 ("only-flag", ["-c"], "null"), ("unknown-short", ["-z", "."], "null"),
 ("unknown-long", ["--nosuchflag", "."], "null"), ("unknown-cluster", ["-cz", "."], "null"),
 ("stream-flag", ["--stream", "."], J), ("tab-flag", ["--tab", "."], J),
 ("seq-flag", ["--seq", "."], J), ("a-flag", ["-a", "."], J), ("C-flag", ["-C", "."], J),
 ("indent-flag", ["--indent", "2", "."], J), ("color-flag", ["--color-output", "."], J),
 ("help-short", ["-h"], ""), ("help-long", ["--help"], ""), ("version-short", ["-V"], ""),
 ("version-long", ["--version"], ""), ("help-with-filter", ["-h", "."], "null"),
 ("version-with-filter", ["-V", "."], "null"), ("help-cluster", ["-ch"], ""),
 ("eq-long", ["--arg=x", "hi", "$x"], "null"), ("eq-fromfile", ["--from-file=" + F1], '{"a": 5}'),
 ("abbrev-long", ["--compact", "."], J), ("single-dash-long", ["-compact-output", "."], J),
 ("flag-after-filter", [".", "-c"], J), ("flag-after-file", [".", IN1, "-c"], ""),
 ("empty-stdin", ["."], ""), ("ws-stdin", ["."], " \n\t"),
 ("bad-json-mid", ["."], "1\n{bad\n2\n"), ("bad-json-first", ["."], "{bad\n"),
 ("trailing-garbage", ["."], "1 x\n"), ("two-vals", ["."], "1 2\n"),
 ("compile-err", [".a +"], "null"), ("runtime-err-mid", [".a"], '{"a":1}\n5\n{"a":2}\n'),
 ("e-compile-err", ["-e", ".a +"], "null"), ("n-compile-err", ["-n", ".a +"], ""),
 ("s-bad-json", ["-s", "."], "1\n{bad\n"), ("R-bad-utf8", ["-R", "."], "ok\n"),
 ("arg-after-filter", [".", "--arg", "x", "hi"], "null"),
 ("args-flag-after-args", ["--args", "$ARGS.positional", "--", "--arg"], "null"),
 ("slurpfile-empty", ["--slurpfile", "x", wf("sempty.json", ""), "$x"], "null"),
 ("rawfile-empty", ["--rawfile", "x", wf("rempty.txt", ""), "$x"], "null"),
 ("f-cluster", ["-cf", F1], '{"a": 5}'), ("f-cluster2", ["-fc", F1], '{"a": 5}'),
 ("arg-eq-name-underscore", ["--arg", "_x", "hi", "$_x"], "null"),
 ("ARGS-in-def", ["--arg", "x", "hi", "def g: $x; g"], "null"),
 ("s-with-R-order", ["-s", "-R", "."], "a\nb\n"), ("e-with-n", ["-n", "-e", "false"], ""),
 ("j-with-r", ["-j", "-r", ".s"], J), ("raw0-with-j", ["--raw-output0", "-j", ".s"], J),
 ("c-with-j-num", ["-c", "-j", "."], J), ("S-with-j", ["-S", "-j", "."], '{"b":1,"a":2}'),
]
for name, args, inp in CELLS:
    b = run(args, inp)
    print("== %s args=%r in=%r" % (name, args, inp[:50]))
    print("   rc=%s out=%r err=%r" % (b[0], b[1][:400], b[2][:300]))
