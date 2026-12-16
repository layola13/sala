#!/usr/bin/env python3
"""Apply the sajq date-builtins patch to sajq.sla + platform.c in cwd.

Anchors (each must occur exactly once):
1. parser bare-builtin block: after the abs line, add four date names
   -> ast kind 123, mode 0=from, 1=to.
2. eval_step5_zero: add kind 123 dispatch to date_node.
3. eval dispatch: route kind 123 to eval_step5_zero.
4. insert date SA snippet before the Step6 regex section header.
5. platform.c fmt_err_msg: add codes 66/67/68 before default.
"""
import sys

sla = open("sajq.sla").read()
snippet = open("date-sa-snippet.txt").read()

def sub_once(src, anchor, repl, label):
    n = src.count(anchor)
    if n != 1:
        print(f"ANCHOR FAIL {label}: count={n}")
        sys.exit(1)
    return src.replace(anchor, repl)

# 1 parser
anchor1 = "        if span_eq_word(st, off, n, 7561825, 3) != 0 { return ast_new(st, 118, 0, 0, 0); };\n"
add1 = anchor1 + """        // Date builtins (muse 54353): fromdate/fromdateiso8601/todate/todateiso8601.
        if span_eq_word(st, off, n, 7310575179089801830, 8) != 0 { return ast_new(st, 123, 0, 0, 0); };
        if span_eq_word2(st, off, n, 7310575179089801830, 13845283292017513, 15) != 0 { return ast_new(st, 123, 0, 0, 0); };
        if span_eq_word(st, off, n, 111550524583796, 6) != 0 { return ast_new(st, 123, 0, 1, 0); };
        if span_eq_word2(st, off, n, 8316289737440915316, 211262257263, 13) != 0 { return ast_new(st, 123, 0, 1, 0); };
"""
sla = sub_once(sla, anchor1, add1, "parser")

# 2 eval_step5_zero dispatch
anchor2 = "    if kind == 118 { nd = s5_abs_node(st, val); };\n"
add2 = anchor2 + "    if kind == 123 { nd = date_node(st, val, mode); };\n"
sla = sub_once(sla, anchor2, add2, "step5zero")

# 3 eval dispatch
anchor3 = "    if kind == 118 { return eval_step5_zero(st, ast, val, outsel); };\n"
add3 = anchor3 + "    if kind == 123 { return eval_step5_zero(st, ast, val, outsel); };\n"
sla = sub_once(sla, anchor3, add3, "evaldispatch")

# 4 snippet before Step6 header
anchor4 = "// ---- Step6 regex builtins (muse 53701) ----"
sla = sub_once(sla, anchor4, snippet + "\n" + anchor4, "snippet")

open("sajq.sla", "w").write(sla)

plat = open("platform.c").read()
anchor5 = '    default: PUTS("sajq: capacity exceeded"); break;'
add5 = """    case 66:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" is not a date string");
        break;
    case 67:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" is not a number of seconds");
        break;
    case 68: PUTS("the date's seconds are out of range"); break;
""" + anchor5
plat = sub_once(plat, anchor5, add5, "platform")
open("platform.c", "w").write(plat)
print("PATCH OK")
