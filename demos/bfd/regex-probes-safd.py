#!/usr/bin/env python3
"""Differential probes for safd regex compile errors and semantics vs bfd.

Builds a corpus of single-char and word filenames (incl. Unicode and an
invalid-UTF-8 name), then compares bfd vs safd (llvm) vs safd-asm on
(rc, sorted stdout, stderr with program-name identity normalized).
"""
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
BFD = ROOT / "bin" / "bfd"
SAFD = ROOT / "safd"
ASM = ROOT / "safd-asm"
CORPUS = ROOT / "probe-corpus-regex"

CHARS = (
    "abcxyzABCXYZ019_"
    "éÉüßàÿ"
    "αβωΩΣς"
    "жЖяЯ"
    "אב"
    "اب٥"
    "कख१"
    "中文漢"
    "あア"
    "한"
    "😀😁"
    "̧́"
    " 　"
    "©®€"
    "aAbB"
)
WORDS = ["abc", "aab", "aaab", "xyz", "a1", "1a", "hello", "HELLO", "HeLLo",
         "foo123", "123foo", "a_b", "a-b", "a.b", "aaaa", "abab", "test",
         "t3st", "z", "zz", "q", "caf\xc3\xa9", "na\xc3\xafve"]


def setup_corpus():
    CORPUS.mkdir(exist_ok=True)
    for f in CORPUS.iterdir():
        if f.is_file():
            f.unlink()
    for ch in CHARS:
        if ch in "/\0":
            continue
        (CORPUS / ("c" + ch)).write_text("x")
    for w in WORDS:
        (CORPUS / w).write_text("x")
    fd = os.open(os.fsencode(CORPUS) + b"/bad\xffname", os.O_CREAT | os.O_WRONLY)
    os.close(fd)


def norm(err: bytes) -> bytes:
    return (err.replace(b"bfd: ", b"safd: ")
               .replace(b"Usage: bfd", b"Usage: safd")
               .replace(b"`bfd -h`", b"`safd -h`"))


def run(binary, args):
    r = subprocess.run([os.fsencode(binary)] + [a if isinstance(a, bytes) else a.encode() for a in args],
                       capture_output=True, timeout=60, cwd=CORPUS)
    out = sorted(r.stdout.split(b"\n"))
    return r.returncode, out, norm(r.stderr)


ERROR_PATTERNS = [
    "[", "[a-", "[]", "[\\]", "[z-a]", "[a-\\d]", "[\\d-a]", "[\\d-\\d]",
    "\\q", "a\\", "[\\q]", "\\1", "\\k", "\\cA", "\\e", "\\8", "\\0", "\\00",
    "(a", "((a)", "(?!ab", "a)", "a**", "*a", "{2}", "({2})", "a{4096}{2}",
    "a{", "a{x}", "a\\{2\\}", "a{2,1}", "a{1x}", "a{2", "a{}", "a{,5}",
    "a{4097}", "a{4096,4097}", "a{0,4097}", "a{1,4097}", "a{4097,}",
    "a{2048,4097}", "a{4097x}", "a{1,x}",
    "(ab){4096}", "(abcd){2048}", "(a|b){4096}", "x{4096}y{4096}z{4096}w{4096}",
    "(ab){2048}c{4096}", "a{4096,8192}", "a{2048,4096}b{2048,4096}",
    "a{4096}b{4096}", "(a|b){2048}", "(ab){2048}c{2048}",
    "(?=a)", "t(?=3)", "(?<=a)b", "(?<!a)b", "(?!a+)", "t(?!36)", "(?!^)",
    "(?!\\b)", "(?![ab])", "(?!\\d)", "(?!\\w)", "(?!\\.)", "(?!a)",
    "(?!(a))", "(?!(?:a))", "(?!(?:ab))", "(?!(?:[a]))", "(?!(?:a|b))",
    "(?!(?:))", "(?!(?:\\d))", "(?!(?:(?:a)))", "(?!(?:a+))", "(?!)", "(?!",
    "(?![a", "(?s)(?!.)a", "(?!.)a",
    "(?iz)a", "(?i", "(?-)a", "(?z)a", "(?#c)a", "(?R)a", "(?)a", "(?iR)a",
    "(?i-:a)", "(?--i)a", "(?i-i)a", "(?i-i:a)", "(?-i-i)a", "(?i-", "(?-",
    "(?i-)a", "(?", "(?U)a+?", "(?U)a+", "a+?+", "a*+", "a++", "a?+", "a{2}+",
    "a*++", "a*?+", "a+*", "a?*", "a*?*", "a+??", "a??", "a{2}??", "^*",
    "\\b*", "(?!a)*", "a{2}{3}",
    "(?P<>a)", "(?<>a)", "(?P<1a>a)", "(?<a b>a)", "(?P<n", "(?P<n>a)(?P<n>b)",
    "(?P=n)", "(?P<", "(?Px", "(?P", "(?<n>a)", "(?P<n>a)", "(?P<_x9>a)",
    "\\x", "\\x4", "\\u123", "[\\x]", "\\U0000004", "\\xzz", "\\U{00000041}",
    "\\u{zz}", "\\u{}", "\\u{D800}", "\\u{110000}", "\\x{41}", "\\u{4}",
    "\\U{41}", "\\U000000411", "\\xg", "\\x4z", "\\xg1", "\\u{1z}", "\\u{12z}",
    "\\u{12", "\\u{", "\\x{", "\\U00110000", "\\uD800", "\\xD800",
    "\\u{00000000000000000041}", "\\x41", "\\u0041", "\\U00000041",
    "[\\b]", "[\\B]", "[\\A]", "[\\z]", "[\\D]", "[\\W]", "[\\S]", "[\\d]",
    "[[:foo:]]", "[[:^alpha:]]", "[[:alpha:]]", "[[:^digit:]]", "[a-[:alpha:]]",
    "[a-[:alpha]", "[[:ascii:]]", "[[:^:]]", "[[:alpha:]-z]", "[]a]", "[^]a]",
    "[a\\-z]", "[\\p{L}-a]", "[\\x41-\\x5A]", "[\\--0]", "[a-b-c]", "[-a]", "[a-]",
    "\\p{Foo}", "\\p{}", "\\p{", "\\p{L", "\\p1", "\\p", "[\\p{Foo}]",
    "\\pZ", "\\pL", "\\p{L}", "\\p{Lu}", "\\p{Ll}", "\\p{N}", "\\p{Nd}",
    "\\p{Lt}", "\\p{M}", "\\p{Zs}", "\\p{Cn}", "\\p{gc=L}", "\\p{sc=Greek}",
    "\\p{scx=Greek}", "\\p{sc=Latn}", "\\p{Greek}", "\\p{Grek}", "\\p{isGreek}",
    "\\p{Age:15.0}", "\\p{Age:16.0}", "\\p{Age:17.0}", "\\p{Age:1.1}",
    "\\p{Age:15}", "\\p{age:15.0}", "\\p{Age=15.0}", "\\p{White_Space}",
    "\\p{Pattern_White_Space}", "\\p{Alphabetic}", "\\p{alpha}", "\\p{isalpha}",
    "\\p{Uppercase}", "\\p{Other_Alphabetic}", "\\p{OAlpha}", "\\p{Garay}",
    "\\p{sc:Greek}", "\\p{gc:L}", "\\p{sc=isGreek}", "\\p{ Greek}",
    "\\p{RI}", "\\p{Gr_Link}", "\\p{Grapheme_Link}", "\\p{Hyphen}",
    "\\p{Assigned}", "\\p{Any}", "\\p{ASCII}", "\\p{Emoji}",
    "(?-u)\\p{L}", "(?-u)\\d", "(?-u)[\\p{L}]", "(?-u)\\pL", "(?u)\\p{L}",
    "(?-u:\\p{L})", "\\P{L}", "\\P{Greek}", "[\\P{L}]", "[\\p{Greek}]",
    "\\p{Block=Greek}", "\\p{Zzzz}", "\\p{Hrkt}", "\\p{Katakana_Or_Hiragana}",
    "\\p{Qaai}", "\\p{Zinh}", "\\p{Common}", "\\p{Inherited}",
    "é", "É", "(?i)é", "(?i)É", "(?i)ω", "[α-ω]", "(?i)[α-ω]", "\\é", "\\α",
    "(?x)a {2}", "(?x)a #c\n{2}", "(?x)[a ]", "(?x)a b", "(?x)\\ a",
    "a|", "|a", "()", "(|)", "a{0}", "a{0,0}", "a{0,}", "(a|){2}",
    "^a", "a$", "\\Aa", "a\\z", "\\ba", "\\Ba", "(?m)^b", "(?s).", ".",
    "[^a]", "[a-c]", "\\d", "\\D", "\\w", "\\W", "\\s", "\\S",
    "caf.", "na.ve", "(?i)hello", "(?i)HELLO", "h(?i)ELLO",
]

GLOB_PATTERNS = ["[", "[]", "[z-a]", "\\", "a{", "[[:foo:]]", "[\\d]", "[a-",
                 "\\q", "a{b", "{a", "*.txt", "a*", "c?", "[a-c]*", "[!a]*",
                 "{a,b}*", "a{b,c}d", "\\*", "[[:alpha:]]*"]

BYTE_CASES = [
    [b"\xff"], [b"a\xc3"], [b"[\xff]"], [b"\\\xff"], [b"[\xc3]"], [b"a[\xff]b"],
    [b"[\xc3\xa9]"], [b"\xc3\xa9"], [b"-F", b"\xff"], [b"-g", b"\xff"],
    [b"-g", b"[\xff]"], [b"[\xed\xa0\x80]"], [b"\xed\xa0\x80"], [b"[\xc0\x80]"],
    [b"\xc0\x80"], [b"bad"], [b"."], [b"^...$"], [b"(?!\xff)a"], [b"[\x80]"],
]

PROP_PATTERNS = []
for name in ["L", "Lu", "Ll", "N", "Nd", "Alphabetic", "Uppercase", "Lowercase",
             "Cased", "Case_Ignorable", "White_Space", "Pattern_White_Space",
             "Pattern_Syntax", "XID_Start", "XID_Continue", "ID_Start",
             "ID_Continue", "Hex_Digit", "ASCII_Hex_Digit", "Emoji",
             "Emoji_Presentation", "Emoji_Modifier", "Emoji_Modifier_Base",
             "Emoji_Component", "Extended_Pictographic", "Regional_Indicator",
             "Dash", "Hyphen", "Quotation_Mark", "Terminal_Punctuation",
             "Sentence_Terminal", "Diacritic", "Extender", "Grapheme_Base",
             "Grapheme_Extend", "Grapheme_Link", "Math", "Radical",
             "Unified_Ideograph", "Ideographic", "IDS_Binary_Operator",
             "IDS_Trinary_Operator", "Bidi_Control", "Bidi_Mirrored",
             "Default_Ignorable_Code_Point", "Deprecated",
             "Logical_Order_Exception", "Variation_Selector", "Soft_Dotted",
             "Join_Control", "Changes_When_Lowercased", "Changes_When_Uppercased",
             "Changes_When_Titlecased", "Changes_When_Casefolded",
             "Changes_When_Casemapped", "Any", "ASCII", "Assigned",
             "Noncharacter_Code_Point", "Other_Alphabetic", "Other_Uppercase",
             "Other_Lowercase", "Other_ID_Start", "Other_ID_Continue",
             "Greek", "Latin", "Han", "Hiragana", "Katakana", "Hangul",
             "Hebrew", "Arabic", "Devanagari", "Cyrillic", "Common",
             "Inherited", "scx=Greek", "scx=Latin", "Age:1.1", "Age:3.0",
             "Age:5.0", "Age:8.0", "Age:12.0", "Age:15.0", "Age:15.1",
             "Age:16.0", "Age:2.1", "Age:6.3", "Age:12.1"]:
    PROP_PATTERNS.append("^c\\p{" + name + "}$")
    PROP_PATTERNS.append("^c\\P{" + name + "}$")


def main():
    setup_corpus()
    bad = 0
    total = 0

    def check(args):
        nonlocal bad, total
        total += 1
        b = run(BFD, args)
        s = run(SAFD, args)
        a = run(ASM, args)
        if not (b == s == a):
            bad += 1
            print("DIFF", args)
            print("  BFD :", b[0], b[2][:160], b[1][:6])
            print("  SAFD:", s[0], s[2][:160], s[1][:6])
            if a != s:
                print("  ASM :", a[0], a[2][:160], a[1][:6])

    for p in ERROR_PATTERNS:
        check(["-t", "f", p])
    for p in PROP_PATTERNS:
        check(["-t", "f", p])
    for p in GLOB_PATTERNS:
        check(["-g", "-t", "f", p])
    for args in BYTE_CASES:
        check(args)
    check(["--and", "[", "a"])
    check(["--and", "\\p{Foo}", "a"])
    check(["-t", "f", "--and", "a{2,1}", "x"])
    print(f"cases {total} diffs {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
