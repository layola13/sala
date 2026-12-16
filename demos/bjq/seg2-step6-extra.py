#!/usr/bin/env python3
"""sajq step6 (muse 53701) counterexample sweep: silent acceptance, mistranslation,
false rejection beyond the six GT rounds. Expectations live from bjq."""
import subprocess, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
BJQ = os.environ.get("BJQ_BIN", "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq")
SAJQ = os.environ.get("SAJQ_BIN", os.path.join(ROOT, "sajq"))
def run(exe, args, inp):
    try:
        p = subprocess.run([exe]+args, input=inp.encode(), capture_output=True, timeout=15)
        return p.returncode, p.stdout.decode("utf-8","replace"), p.stderr.decode("utf-8","replace")
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"
C = []
def add(name, filt, inp): C.append((name, [filt], inp))
# silent acceptance: arity / types / shadowing
add("arity-test3", 'test("a";"i";"x")', '"a"')
add("arity-match0", 'try match catch .', '"a"')
add("type-match-num", 'try match(1) catch .', '"a"')
add("type-test-null", 'try test(null) catch .', '"a"')
add("type-flags-num", 'try match("a";1) catch .', '"a"')
add("type-input-num", 'try match("a") catch .', '5')
add("type-input-null", 'try test("a") catch .', 'null')
add("type-splits-num", 'try splits(",") catch .', '5')
add("shadow-test", 'def test(x): 99; test("a")', '"a"')
add("shadow-match", 'def match(x): 7; match("a")', '"a"')
add("shadow-scan0", 'def scan: 3; scan', '"a"')
# silent acceptance: pattern rejects
for nm, pat in [("backref-k", "\\\\k<x>"), ("backref-num", "(a)\\\\1"), ("lookbehind", "(?<=a)b"),
  ("double-quant", "a**"), ("brace-then-brace", "a{2}{3}"), ("flag-unclosed", "(?i"),
  ("group-q-end", "(?"), ("range-to-class", "[a-\\\\d]"), ("prop-empty", "\\\\p{}"),
  ("prop-sc-empty", "\\\\p{sc=}"), ("prop-gc-cs", "\\\\p{gc=Cs}"), ("prop-surrogate-long", "\\\\p{Surrogate}"),
  ("brace-comma5", "a{,5}"), ("name-empty2", "(?<>a)"), ("name-digit", "(?<1>a)"),
  ("brace-astronomical", "x{100000000}"), ("hex-surrogate", "\\\\uD800"), ("class-empty", "[]"),
  ("class-neg-empty", "[^]"), ("ctrl-esc", "\\\\cA"), ("atomic", "(?>a)"), ("cond", "(a)?(?(1)b|c)"),
  ("comment-group", "a(?#c)b"), ("poslook2", "a(?=b)"), ("named-backref2", "(?<x>a)\\\\k<x>")]:
    add("rej-"+nm, 'try match("%s") catch .' % pat, '"aa"')
add("accept-iscs", 'try match("\\\\p{IsCs}") catch .', '"a"')
add("accept-negcs", 'try match("\\\\p{^Cs}") catch .', '"a"')
add("accept-scx-common", 'try match("\\\\p{scx=Common}") catch .', '"5"')
add("accept-brace4096", 'try (match("a{4096}") | .length) catch .', '"' + "a"*4096 + '"')
add("accept-ungreedy", 'match("(?U)a+")', '"aaa"')
add("accept-xcomment", 'match("(?x)a b # hi\\nc")', '"abc"')
# possessive semantics
add("poss-plain", 'match("a++")', '"aaa"')
add("poss-class-block", 'match("[0-9]++[0-9]")', '"123"')
add("poss-star", 'match("a*+a")', '"aaa"')
add("poss-brace13", 'match("a{1,3}+a")', '"aaa"')
add("poss-alt", 'match("a++|a")', '"aaa"')
add("poss-mid", 'match("x(a++)y")', '"xaay"')
add("poss-dot", 'match(".++a")', '"ba"')
add("poss-quest1", 'match("a?+a")', '"aa"')
add("poss-ncg-single", 'match("(?:a)++a")', '"aaa"')
add("poss-flaggroup2", 'match("(?i:a)++A")', '"aaa"')
# empty / nested captures
add("cap-starstar-aa", 'match("(a*)*")', '"aa"')
add("cap-triple-star", 'match("((a*)*)*")', '"b"')
add("cap-alt-star-aa", 'match("(a|)*")', '"aa"')
add("cap-plus-empty", 'match("(a*)+")', '"b"')
add("cap-alt-groups", 'match("((a)|(b))*")', '"ab"')
add("cap-quest-star", 'match("(a?)*")', '"a"')
add("cap-empty-star-empty", 'match("()*")', '""')
add("cap-lazy-starstar", 'match("(a*)*?")', '"aa"')
add("cap-opt-null", 'match("(a)(b)?")', '"a"')
add("cap-star-b", 'match("(a*)b")', '"b"')
add("cap-unicode-off", 'match("é(b)")', '"aéb"')
add("cap-named-mix", 'capture("(?<x>[0-9]+)-([0-9]+)")', '"12-34"')
# flag scope
add("scope-leak1", 'match("((?i)a)b")', '"AB"')
add("scope-top", 'match("(?i)(a)b")', '"AB"')
add("scope-dotall-leak", 'match("((?s).)x")', '"\\nx"')
add("scope-mid", 'match("a(?i)b")', '"aB"')
add("scope-group-off", 'match("(?i:a)b")', '"Ab"')
add("scope-neg-after", 'match("(?i)(?-i:a)b")', '"Ab"')
add("scope-nested", 'match("((?i)(a))b")', '"AB"')
# global iteration / empty matches
add("g-empty-star", 'match("a*";"g")', '"baa"')
add("scan-empty", '[scan("a*")]', '"baa"')
add("splits-empty-pat", 'splits("")', '"ab"')
add("splits-star", 'splits("a*")', '"baab"')
add("gsub-empty", 'gsub("";"X")', '"ab"')
add("sub-empty", 'sub("";"X")', '"ab"')
add("g-anchor", 'match("^a";"g")', '"aa"')
add("g-anchor-m", 'match("^b";"gm")', '"a\\nb\\nb"')
# sub replacement semantics
add("sub-gen", 'sub("[0-9]"; "x", "y")', '"a1b"')
add("sub-cap-ref", 'sub("(?<d>[0-9]+)"; "<\\(.d)>")', '"a12b"')
add("sub-repl-err", 'try sub("[0-9]"; error("e")) catch .', '"a1b"')
add("gsub-cap-ref", 'gsub("(?<d>[0-9])"; "\\(.d)\\(.d)")', '"a1b2"')
add("sub-nomatch", 'sub("z";"X")', '"abc"')
add("sub-empty-repl", 'sub("[0-9]+";"")', '"a12b"')
add("sub-repl-num", 'try sub("[0-9]"; 5) catch .', '"a1b"')
# case folding / classes / anchors
add("fold-kelvin", 'match("k";"i")', '"\\u212a"')
add("fold-class-kelvin", 'match("[a-z]";"i")', '"\\u212a"')
add("fold-sharp-s", 'match("ß";"i")', '"ß"')
add("anchor-z-nl", 'test("a\\\\z")', '"a\\n"')
add("anchor-Z-nl", 'test("a\\\\Z")', '"a\\n"')
add("anchor-wb-uni", 'match("\\\\bé")', '" é "')
add("class-rbracket", 'match("[]a]")', '"]"')
add("class-neg-rbracket", 'match("[^]a]")', '"b"')
add("class-and-nested", 'match("[\\\\p{L}&&\\\\p{Lu}]")', '"A"')
add("class-and-chain", 'try match("[a&&b&&c]") catch .', '"a"')
add("dot-emoji", 'match(".")', '"😀"')
add("dot-nl-s", 'match(".";"s")', '"\\n"')
add("brace-zero", 'match("a{0}b")', '"b"')
add("brace-exact33", 'match("a{3,3}")', '"aaa"')
add("lazy-brace", 'match("a{2,3}?")', '"aaa"')
# streaming / composition
add("stream-regex-err", 'try (match("a"), error("x")) catch .', '"a"')
add("stream-limit-g", 'limit(1; match("[0-9]";"g"))', '"a1b2"')
add("stream-first-match", 'first(match("[0-9]";"g"))', '"a1b2"')
add("stream-collect-g", '[match("[0-9]";"g")]', '"a1b2"')
add("stream-badpat-try", 'try (test("["), 1) catch .', '"a"')
add("stream-pat-gen", 'try (match("[0-9]", "[") ) catch .', '"a1"')
add("stream-flags-gen", 'try (match("a"; "i", "x")) catch .', '"A"')
add("compose-pipe", '"a1b2" | [scan("[0-9]")] | map(tonumber) | add', 'null')
add("compose-obj", '{n: (match("[0-9]+") | .string)}', '"a42b"')
add("del-tojson", 'tojson', '"\\u007f"')
add("del-csv", '@csv', '["\\u007f"]')
add("split-re-flags2", 'try split("[0-9]+"; null) catch .', '"a1b2"')
add("split-re2", 'try split("[0-9]+"; "") catch .', '"a1b2"')
def main():
    fails = []
    stderr_diffs = 0
    for name, args, inp in C:
        a = run(SAJQ, args, inp)
        b = run(BJQ, args, inp)
        if a[0] != b[0] or a[1] != b[1]:
            fails.append((name, args, inp, a, b))
        elif a[2] != b[2]:
            stderr_diffs += 1
    print("cells=%d fails=%d stderr_diffs=%d" % (len(C), len(fails), stderr_diffs))
    for name, args, inp, a, b in fails:
        print("FAIL %s args=%r in=%r" % (name, args, inp[:60]))
        print("  sajq rc=%s out=%r err=%r" % (a[0], a[1][:240], a[2][:160]))
        print("  bjq  rc=%s out=%r err=%r" % (b[0], b[1][:240], b[2][:160]))
    return 1 if fails else 0
if __name__ == "__main__":
    sys.exit(main())
