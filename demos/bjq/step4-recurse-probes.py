import subprocess, json

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
JQ = "/usr/bin/jq"
SL = "/media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src/sajq"
SA = "/media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src/sajq-asm"

DEEP60 = "[" * 60 + "1" + "]" * 60
DEEP300 = "[" * 300 + "1" + "]" * 300
DEEPOBJ = '{"a":' * 40 + "1" + "}" * 40

CELLS = [
    # core preorder
    ("..", '{"a":[1,{"b":2}]}'), ("..", "[1,[2,3]]"), ("..", "5"), ("..", "null"),
    ("..", '"x"'), ("..", "{}"), ("..", "[]"), ("..", '{"a":1,"b":2}'),
    ("..", '{"b":1,"a":{"b":2,"a":3}}'), ("..", '{"a":1,"a":2}'),
    ("..", "[1,[2,[3,[4]]]]"), ("..", "[[1,2],[3]]"), ("..", "true"), ("..", "1.5"),
    ("..", DEEP60), ("..", DEEP300), ("..", DEEPOBJ),
    ("..", "[" * 128 + "1" + "]" * 128), ("..", "[" * 129 + "1" + "]" * 129),
    (".", "[" * 129 + "]" * 129), (".", '{"a":' * 129 + "1" + "}" * 129),
    (".", '[{"a":' * 64 + "1" + "}]" * 64), (".", '[{"a":' * 65 + "1" + "}]" * 65),
    ("..|..", "[1,[2]]"), ("..|..|..", "[1]"), ("(..)", "[1]"), ("((..))", "[1,[2]]"),
    # postfix segments on ..
    ("..[]", "[1,[2]]"), ("..[0]", "[1,[2]]"), ("..[]?", "[1,[2]]"), ("..[0]?", "[1,[2]]"),
    ("..[1:2]", "[1,[2,3]]"), (".. .a", '{"a":1}'), (".. [0]", "[1,[2]]"), (".. []", "[1,[2]]"),
    ("..|.[0]?", "[1,[2]]"), ("..|.[0]", "[1,[2]]"), ("..|.[]?", "[1,[2]]"), ("..|.a", '{"a":{"a":2}}'),
    ("..|.[\"a\"]?", '{"a":{"a":2}}'), ("..|.[1:2]", "[1,[2,3]]"),
    # term-level ?
    ("..?", "5"), ("..?", "[1]"), ("..??", "[1]"), (".. ?", "[1]"), ("(..)?", "[1]"),
    ("..?//7", "null"), ("..//7", "5"), ("..//7", "null"), ("..//..", "null"), ("..//..", "[null]"),
    # pipes / comma / select / length / not
    ("..|.", "[1]"), ("..|length", '[1,"ab"]'), ("..|select(.)", "[0,false,null,1]"),
    ("select(..)", "5"), ("select(..==2)", "[1,2]"), ("..|not", "[true]"),
    ("1,..", "[1]"), ("..,2", "[1]"), ("..,. ", "[1]"), ("..|1+length", '[1,"ab"]'),
    ("..==..", "[1]"), ("..|{x:.}", "[1]"), ("..|{x:..}", "[1]"), ("{x:..}", "[1,[2]]"),
    ("[..]", "[1,[2]]"), ("[[..]]", "[1]"), ("..|[[.]]", "[1]"), ("[.[]|..]", "[[1],[2]]"),
    (".[]|..", "[[1],[2]]"), (".a|..", '{"a":[1]}'), ("(.a)|..", '{"a":[1]}'),
    ("..|select(.>1)", "[1,[2,3]]"), ("..|select(.==\"x\")", '["x",["y"]]'),
    # subscript / slice generators
    (".[..]", "[10,20,30]"), (".[..]", '{"a":1}'), (".[..]", "[[1],2]"),
    (".[..:2]", "[10,20,30]"), (".[:..]", "[10,20,30]"), (".[..]", "5"),
    (".[..]?", "[10,20]"), (".[..]?//9", "[10,20]"),
    # unary / binop streaming (binop atomicity is the known bjq/jq residual)
    ("-..", "[1,-2]"), ("..|-.", "[1,-2]"), ("..+..", "[1]"), ("..+.", "[1]"),
    ("..|1/0", "5"), ("..|error", "5"),
    # compile-error hunts (silent acceptance)
    (".a..", '{"a":{"b":1}}'), ("..a", '{"a":1}'), ("...", "5"), ("....", "5"),
    (". ..", "5"), (".. ..", "[1]"), (".a..b", '{"a":{"b":3}}'), (".a ..", '{"a":[1]}'),
    (".[]..", "[[1],[2]]"), ("..a?", '{"a":1}'), (".. ?.a", "[1]"), ("..|", "[1]"),
    ("|..", "[1]"), ("..|..|", "[1]"), ("[..", "[1]"), ("(..", "[1]"),
    (".[..", "[1]"), ("..)", "[1]"), ("..]", "[1]"), ("..}", "[1]"),
    ("..|..a", "[1]"), (".....", "5"), (".. ..|.", "[1]"),
    # whitespace / false-reject hunts
    (" .. ", "[1]"), (".. | .", "[1]"), ("[ .. ]", "[1]"), ("{x: ..}", "[1]"),
    (".[ .. ]", "[1,2]"), ("..| .[0]?", "[1,[2]]"), ("\t..\n", "[1]"),
]

def run(binpath, filt, inp):
    try:
        p = subprocess.run([binpath, "-c", filt], input=inp.encode(), capture_output=True, timeout=10)
        return p.returncode, p.stdout.decode(errors="replace")
    except subprocess.TimeoutExpired:
        return -99, "TIMEOUT"

counts = {"MATCH": 0, "MISSING": 0, "DIFF": 0, "BDIV": 0, "GTDIV": 0}
bad = []
for filt, inp in CELLS:
    rb, ob = run(BJQ, filt, inp)
    rj, oj = run(JQ, filt, inp)
    rl, ol = run(SL, filt, inp)
    ra, oa = run(SA, filt, inp)
    gtdiv = not (rb == rj and ob == oj)
    if gtdiv: counts["GTDIV"] += 1
    bdiv = not (rl == ra and ol == oa)
    if bdiv: counts["BDIV"] += 1
    if rl == rb and ol == ob:
        cls = "MATCH"; counts["MATCH"] += 1
    elif rb == 0 and rl != 0:
        cls = "MISSING"; counts["MISSING"] += 1
    else:
        cls = "DIFF"; counts["DIFF"] += 1
    if cls != "MATCH" or bdiv:
        bad.append((filt, inp[:40], "bjq", rb, ob.strip().replace("\n", "|")[:100],
                    "jq", rj, oj.strip().replace("\n", "|")[:100],
                    "sajq", rl, ol.strip().replace("\n", "|")[:100], cls,
                    "BDIV" if bdiv else "", "GTDIV" if gtdiv else ""))
for b in bad:
    print(" | ".join(str(x) for x in b))
print("SUMMARY", json.dumps(counts), "cells", len(CELLS))
