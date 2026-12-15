#!/usr/bin/env python3
# sajq equal patch2 (muse 55515): eval_binop kind22 called cmp_values
# unconditionally before values_equal, so ==/!= still hit the cmp
# depth guard (slot106=8000) at depth 8000. Only ordering ops
# (op 2..5) need cmp; ==/!= (op 0/1) go straight to values_equal.
import pathlib

P = pathlib.Path(__file__).with_name("sajq.sla")
s = P.read_text(encoding="utf-8")

old = """            if kind == 22 {
                let c: i64 = cmp_values(st, xv, yv);
                let op: u64 = 0; LOAD64_AT(op, OFFSET_PTR(OFFSET_PTR(st, 1207963648), (ast * 4 + 2) * 8));
                let keep: i32 = 0;"""
new = """            if kind == 22 {
                let op: u64 = 0; LOAD64_AT(op, OFFSET_PTR(OFFSET_PTR(st, 1207963648), (ast * 4 + 2) * 8));
                let c: i64 = 0;
                if op >= 2 { c = cmp_values(st, xv, yv); };
                let keep: i32 = 0;"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
P.write_text(s, encoding="utf-8")
print("PATCH2_OK")
