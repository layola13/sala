import subprocess, json

BJQ = "/media/vdb/xiaohuoji-work/bjq-50517/bin/bjq"
JQ = "/usr/bin/jq"
SL = "/media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src/sajq"
SA = "/media/vdb/xiaohuoji-work/bjq-50517/sajq-seg1/src/sajq-asm"

CELLS = [
    # binop collect + combine partials
    ("(1,2)+(10,\"x\")", "null"), ("1+(10,\"x\")", "null"), ("(1,1/0)+10", "null"),
    ("1+(10,1/0)", "null"), ("(1,2)-(10,\"x\")", "null"), ("(1,2)%(3,0)", "null"),
    ("(1,2)+(10,20)", "null"), ("(1,2)==(2,2)", "null"), ("(1,2)<(3,\"x\")", "null"),
    ("((1,2)+(10,\"x\"))?", "null"), ("((1,1/0)+10)?", "null"), ("(1+(10,1/0))?", "null"),
    ("((1,2)+(10,\"x\"))|.+100", "null"), ("(((1,2)+(10,\"x\"))|.+100)?", "null"),
    ("((1,2)+(10,\"x\")),5", "null"), ("(((1,2)+(10,\"x\")),5)?", "null"),
    ("[((1,2)+(10,\"x\"))?]", "null"), ("((1,2)+(10,\"x\"))?|.+100", "null"),
    ("((1,2)+(10,\"x\"))//9", "null"), ("(((1,2)+(10,\"x\"))//9)?", "null"),
    ("((1,2)+(10,\"x\"))==11", "null"), ("-((1,2)+(10,\"x\"))", "null"),
    ("{v:((1,2)+(10,\"x\"))}", "null"), ("({v:((1,2)+(10,\"x\"))})?", "null"),
    ("(1,2)+((3,4)+(10,\"x\"))", "null"), ("((1,2)+((3,4)+(10,\"x\")))?", "null"),
    ("..+..", "[1]"), ("..+.", "[1]"), ("(.[])+10", "[1,\"x\"]"), ("((.[])+10)?", "[1,\"x\"]"),
    ("(1,2)*\"ab\"", "null"), ("\"ab\"*(1,-1)", "null"), ("(1,2)/\"x\"", "null"),
    ("((1,2)+(10,\"x\"))?//9", "null"), ("((1,1/0)+10)?//9", "null"),
    # select collect
    ("select((.a,.b+1))", '{"a":true,"b":"x"}'), ("select((true,1/0))", "5"),
    ("select((true,1/0))?", "5"), ("(select((.a,.b+1)))?", '{"a":true,"b":"x"}'),
    ("select((false,true))", "5"), ("select(.a,.b)", '{"a":false,"b":true}'),
    ("select(((1,2)+(10,\"x\"))>11)", "null"), ("(select(((1,2)+(10,\"x\"))>11))?", "null"),
    ("select(.>1)", "2"), ("select(.>1)", "1"), ("(.[]|select(.>1))", '[1,"x",3]'),
    # neg collect + partials
    ("-(1,\"a\")", "null"), ("-(1,1/0)", "null"), ("-(1,2)", "null"),
    ("(-(1,\"a\"))?", "null"), ("(-(1,1/0))?", "null"), ("-(.[])", '[1,"a",2]'),
    ("(-(.[]))?", '[1,"a",2]'), ("(-(1,\"a\"))|.+100", "null"), ("((-(1,\"a\"))|.+100)?", "null"),
    # objcons collect
    ("{v:(.a,.b+1)}", '{"a":1,"b":"x"}'), ("{v:(1,1/0)}", "null"),
    ("{a:1,b:(2,\"x\"+1)}", "null"), ("{a:(1,2),b:(3,\"x\"+1)}", "null"),
    ("{a:(1,2),b:3}", "null"), ("{v:(1,1/0)}?", "null"), ("({a:(1,2),b:(3,1/0)})?", "null"),
    ("{v:(.[])}", '[1,"x"]'), ("{v:(1,2)}?", "null"), ("{v:((1,2)+(10,\"x\"))?}", "null"),
    # andor collect + short-circuit
    ("(true,1/0) and true", "null"), ("true and (true,1/0)", "null"),
    ("(false,1/0) and true", "null"), ("(true,1/0) or false", "null"),
    ("false or (true,1/0)", "null"), ("false and (1/0)", "null"), ("true or (1/0)", "null"),
    ("(false,true) and (1/0)", "null"), ("true and (false,1/0)", "null"),
    ("(true,false) and (true,false)", "null"), ("(true,false) or (true,false)", "null"),
    ("((true,1/0) and true)?", "null"), ("false and ((1,2)+(10,\"x\"))", "null"),
    ("((1,2)+(10,\"x\")) and true", "null"),
    # comma / pipe streaming + origin rules
    ("(1,1/0,2)", "null"), ("(1,2,1/0)", "null"), ("(1,1/0)?", "null"),
    ("((1,1/0)|.+10)", "null"), ("((1,1/0)|.+10)?", "null"),
    ("((1,2)|(.+10,1/0))", "null"), ("((1,2)|(.+10,1/0))?", "null"),
    ("((1,1/0)|(.+10,1/0))?", "null"), ("((1,1/0)|(.+10,1/0))", "null"),
    ("((1,2)|((.+10,.+20)+(100,\"x\")))?", "null"), ("((1,2)|((.+10,.+20)+(100,\"x\")))", "null"),
    ("(((1,1/0)|.+10),5)?", "null"), ("(((1,1/0)|.+10),5)", "null"),
    ("((.[]|.a)?)", "[{\"a\":1},5,{\"a\":3}]"), ("(.[]|.a)", "[{\"a\":1},5,{\"a\":3}]"),
    ("((1,1/0)|.+10)?|.+100", "null"),
    # alt collect origin
    ("(1,1/0)//7", "null"), ("(false,1/0)//7", "null"), ("(false,null)//7", "null"),
    ("((1,1/0)//7)?", "null"), ("(((1,1/0)//7),5)", "null"), ("(((1,1/0)//7),5)?", "null"),
    ("(1/0)//7", "null"), ("..//7", "null"),
    # arraycons collect
    ("[(1,1/0)]", "null"), ("([(1,1/0)])?", "null"), ("[(1,2)]", "null"),
    # seg errors under term opt
    ("(.[true])?", '{"a":1}'), ("(.[0])?", '"x"'), ("(.a)?", "5"), ("(.[])?", "5"),
    ("(.[1/0])?", "[1]"), ("(.a[1/0])?", '{"a":[1]}'),
    ("(.[\"a\",\"b\"].c)?", '{"a":{"c":1},"b":5}'), (".[\"a\",\"b\"].c", '{"a":{"c":1},"b":5}'),
    ("(.a.b)?", '{"a":5}'), ("(.a.b)", '{"a":5}'),
    # nested opt
    ("((1,2)+(10,\"x\"))??", "null"), ("(((1,2)+(10,\"x\"))?)?", "null"),
    ("((1,1/0)+10)??", "null"), ("(select((true,1/0))?)?", "5"),
    # NaN ordering vs equality (bjq: NaN below all numbers, NaN~NaN for
    # ordering, NaN != NaN for equality, deep)
    ("((1e308*10)*0)==((1e308*10)*0)", "null"), ("((1e308*10)*0)!=((1e308*10)*0)", "null"),
    ("((1e308*10)*0)<((1e308*10)*0)", "null"), ("((1e308*10)*0)<=((1e308*10)*0)", "null"),
    ("((1e308*10)*0)>((1e308*10)*0)", "null"), ("((1e308*10)*0)>=((1e308*10)*0)", "null"),
    ("((1e308*10)*0)<1", "null"), ("1<((1e308*10)*0)", "null"),
    ("((1e308*10)*0)<-1e999", "null"), ("-((1e308*10)*0)<((1e308*10)*0)", "null"),
    ("[((1e308*10)*0)]==[((1e308*10)*0)]", "null"), ("[((1e308*10)*0)]<[((1e308*10)*0)]", "null"),
    ("{a:((1e308*10)*0)}=={a:((1e308*10)*0)}", "null"), ("{a:((1e308*10)*0)}<{a:((1e308*10)*0)}", "null"),
    ("[((1e308*10)*0),1]-[((1e308*10)*0)]", "null"), ("[[((1e308*10)*0)]]==[[((1e308*10)*0)]]", "null"),
    ("-0==0", "null"), ("1e999==1e999", "null"), ("1e999<2e999", "null"),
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
        bad.append((filt, inp[:30], "bjq", rb, ob.strip().replace("\n", "|")[:80],
                    "jq", rj, oj.strip().replace("\n", "|")[:80],
                    "sajq", rl, ol.strip().replace("\n", "|")[:80], cls,
                    "BDIV" if bdiv else "", "GTDIV" if gtdiv else ""))
for b in bad:
    print(" | ".join(str(x) for x in b))
print("SUMMARY", json.dumps(counts), "cells", len(CELLS))
