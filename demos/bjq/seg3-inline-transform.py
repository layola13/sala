#!/usr/bin/env python3
"""sajq seg3 prep-3 prototype: source-level inline of leaf accessors in hot parse fns.

Transforms (hot fns only):
 in_byte(st,E) -> AT_BYTE(inbuf,E), inbuf cached at fn entry
 in_ptr(st) -> inbuf
 is_digit(E) != 0 -> (E >= 48 && E <= 57); == 0 -> (E < 48 || E > 57)
 is_ws(E) != 0 -> (E == 32 || E == 9 || E == 10 || E == 13)
 buf fns -> OFFSET_PTR(st, const)
 scratch_get(st,E) / ld64(B,I) / st_get(st,K) -> hoisted temp LOAD64_AT
 st_set(st,K,V) / sd64(B,I,V) -> STORE64_AT(OFFSET_PTR(...), V)
Hoisted reads are pure; lines starting with `while` keep st_get calls (counted).
"""
import re, sys

HOT = {"skip_ws","scalar_delim_ok","parse_number","match_word","parse_value",
       "parse_array","parse_object","node_new","scratch_push","scratch_get",
       "strs_byte","fstrs_byte","dedupe_pairs","decode_run","decode_string"}
BUF = {"nodes_buf":4096,"childs_buf":67108864,"pairs_buf":100663296,
       "strs_buf":150994944,"scratch_buf":285212672,"fstrs_buf":314572800}
ctr = [0]
stats = {"in_byte":0,"is_digit":0,"is_ws":0,"buf":0,"st_get":0,"st_set":0,
         "ld64":0,"sd64":0,"scratch_get":0,"while_residual_st_get":0,"in_ptr":0}

def split_args(s):
    args=[]; depth=0; cur=""
    for ch in s:
        if ch=="(": depth+=1
        elif ch==")": depth-=1
        if ch=="," and depth==0:
            args.append(cur.strip()); cur=""
        else: cur+=ch
    if cur.strip()!="": args.append(cur.strip())
    return args

def find_call(line, name):
    """return (start,end,args) for first name(...) with balanced parens, else None"""
    i = line.find(name+"(")
    while i>0 and (line[i-1].isalnum() or line[i-1]=="_"):
        i = line.find(name+"(", i+1)
    if i<0: return None
    j = i+len(name)+1; depth=1; k=j
    while k<len(line) and depth>0:
        if line[k]=="(": depth+=1
        elif line[k]==")": depth-=1
        k+=1
    if depth!=0: return None
    return i, k, split_args(line[j:k-1])

def tmp():
    ctr[0]+=1; return "_t%d"%ctr[0]

def transform_line(line, hoists):
    # in_byte / in_ptr
    while True:
        m = find_call(line, "in_byte")
        if not m: break
        i,k,args = m
        assert args[0]=="st", line
        line = line[:i]+"AT_BYTE(inbuf, "+args[1]+")"+line[k:]
        stats["in_byte"]+=1
    while True:
        m = find_call(line, "in_ptr")
        if not m: break
        i,k,args = m
        line = line[:i]+"inbuf"+line[k:]
        stats["in_ptr"]+=1
    # is_digit / is_ws with comparison
    for fn, ne, eq in (("is_digit","(%s >= 48 && %s <= 57)","(%s < 48 || %s > 57)"),
                       ("is_ws","(%s == 32 || %s == 9 || %s == 10 || %s == 13)",None)):
        while True:
            m = find_call(line, fn)
            if not m: break
            i,k,args = m
            e = args[0]
            rest = line[k:]
            if rest.startswith(" != 0"):
                rep = ne % ((e,)*ne.count("%s"))
                line = line[:i]+rep+line[k+5:]
            elif rest.startswith(" == 0") and eq:
                rep = eq % ((e,)*eq.count("%s"))
                line = line[:i]+rep+line[k+5:]
            else:
                raise SystemExit("unhandled %s context: %s"%(fn,line))
            stats[fn]+=1
    # buf fns
    for fn, off in BUF.items():
        while True:
            m = find_call(line, fn)
            if not m: break
            i,k,args = m
            assert args[0]=="st", line
            line = line[:i]+("OFFSET_PTR(st, %d)"%off)+line[k:]
            stats["buf"]+=1
    # scratch_get -> hoist
    while True:
        m = find_call(line, "scratch_get")
        if not m: break
        i,k,args = m
        t = tmp()
        hoists.append("let %s: u64 = 0; LOAD64_AT(%s, OFFSET_PTR(OFFSET_PTR(st, 285212672), (%s) * 8));"%(t,t,args[1]))
        line = line[:i]+t+line[k:]
        stats["scratch_get"]+=1
    # ld64 -> hoist
    while True:
        m = find_call(line, "ld64")
        if not m: break
        i,k,args = m
        t = tmp()
        hoists.append("let %s: u64 = 0; LOAD64_AT(%s, OFFSET_PTR(%s, (%s) * 8));"%(t,t,args[0],args[1]))
        line = line[:i]+t+line[k:]
        stats["ld64"]+=1
    # st_get -> hoist (skip while-condition lines)
    is_while = line.lstrip().startswith("while")
    while True:
        m = find_call(line, "st_get")
        if not m: break
        if is_while:
            stats["while_residual_st_get"]+=1; break
        i,k,args = m
        t = tmp()
        hoists.append("let %s: u64 = 0; LOAD64_AT(%s, OFFSET_PTR(st, %s * 8));"%(t,t,args[1]))
        line = line[:i]+t+line[k:]
        stats["st_get"]+=1
    # st_set -> STORE
    while True:
        m = find_call(line, "st_set")
        if not m: break
        i,k,args = m
        line = line[:i]+("STORE64_AT(OFFSET_PTR(st, %s * 8), %s)"%(args[1],args[2]))+line[k:]
        stats["st_set"]+=1
    # sd64 -> STORE
    while True:
        m = find_call(line, "sd64")
        if not m: break
        i,k,args = m
        line = line[:i]+("STORE64_AT(OFFSET_PTR(%s, (%s) * 8), %s)"%(args[0],args[1],args[2]))+line[k:]
        stats["sd64"]+=1
    return line

def main():
    src = open(sys.argv[1]).read().split("\n")
    out = []
    cur = None; depth = 0; need_inbuf = False; fn_start_idx = None
    for line in src:
        m = re.match(r"fn (\w+)\(", line)
        if m and depth==0:
            cur = m.group(1); fn_start_idx = len(out)
            need_inbuf = False
        if cur in HOT and depth>=0 and not line.startswith("fn "):
            hoists = []
            new = transform_line(line, hoists)
            if "AT_BYTE(inbuf" in new or "inbuf" in new:
                need_inbuf = True
            indent = line[:len(line)-len(line.lstrip())]
            for h in hoists:
                out.append(indent+h)
            out.append(new)
            if line.rstrip().endswith("{") and fn_start_idx is not None and len(out)-1==fn_start_idx:
                pass
        else:
            out.append(line)
        depth += line.count("{") - line.count("}")
        if cur and depth==0 and line.strip()=="}":
            if cur in HOT and need_inbuf:
                # insert inbuf decl right after fn signature line
                out.insert(fn_start_idx+1, "    let inbuf: ptr = in_ptr(st);")
            cur = None; fn_start_idx = None
    open(sys.argv[2],"w").write("\n".join(out))
    print(stats)

if __name__=="__main__":
    main()
