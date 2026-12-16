#!/usr/bin/env python3
# muse 56118 ewd next segment: frame-ize eval_binop (tag 11).
# Operand evals suspend via susp_perm so defcalls inside binop operands
# bill slot65 live frames instead of native weighted depth (slot118),
# fixing bind-arith 2748 false-reject. Semantics copied 1:1 from the
# native eval_binop: right operand first (bjq right-outer order),
# empty right skips left, atomic error handling unchanged.
import pathlib, sys
p = pathlib.Path("sajq.sla")
s = p.read_text()
old_start = s.index("fn eval_binop(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {")
old_end = s.index("// and/or collect the left operand", old_start)
new = '''// Binop frame (tag 11): operand evals suspend so defcalls inside
// operands bill slot65 frames, not native weighted depth.
// Fields: 5 pmark, 6 rmark, 7 rend, 8 lmark, 9 lend, 10 rast.
// Stages: 0 eval right, 1 right done -> eval left, 2 left done -> combine.
fn drive_binop(st: ptr, fb: u64) -> i32 {
    let ast: u64 = cont_get(st, fb, 2);
    let val: u64 = cont_get(st, fb, 3);
    let outsel: u64 = cont_get(st, fb, 4);
    let stage: u64 = cont_get(st, fb, 1);
    let kind: u64 = 0; LOAD64_AT(kind, OFFSET_PTR(OFFSET_PTR(st, 1207963648), (ast * 4 + 0) * 8));
    if stage == 0 {
        let rast: u64 = 0; LOAD64_AT(rast, OFFSET_PTR(OFFSET_PTR(st, 1207963648), (ast * 4 + 2) * 8));
        if kind == 22 { rast = ast_get(st, ast, 3); };
        cont_set(st, fb, 10, rast);
        cont_set(st, fb, 5, list_len(st, 1));
        cont_set(st, fb, 6, list_len(st, 2));
        cont_set(st, fb, 1, 1);
        susp_perm(st);
        let rc0: i32 = eval(st, rast, val, 2);
        if rc0 == 2 { return 2; };
        stage = 1;
    };
    if stage == 1 {
        let rmark: u64 = cont_get(st, fb, 6);
        let rend: u64 = list_len(st, 2);
        cont_set(st, fb, 7, rend);
        let rerr: u64 = 0; LOAD64_AT(rerr, OFFSET_PTR(st, 34 * 8));
        st_set(st, 34, 0);
        if rerr != 0 {
            discard_set(st, outsel, list_len(st, outsel));
            err_collect(st);
            list2_compact(st, rmark, rend);
            st_set(st, 34, rerr);
            return 0;
        };
        if rend == rmark {
            // Empty right operand: no pairs, and the left operand is not
            // evaluated at all (bjq right-outer order).
            return 1;
        };
        cont_set(st, fb, 8, list_len(st, 2));
        cont_set(st, fb, 1, 2);
        susp_perm(st);
        let rc1: i32 = eval(st, ast_get(st, ast, 1), val, 2);
        if rc1 == 2 { return 2; };
        stage = 2;
    };
    let pmark: u64 = cont_get(st, fb, 5);
    let rmark2: u64 = cont_get(st, fb, 6);
    let rend2: u64 = cont_get(st, fb, 7);
    let lmark: u64 = cont_get(st, fb, 8);
    let lend: u64 = list_len(st, 2);
    cont_set(st, fb, 9, lend);
    let lerr: u64 = 0; LOAD64_AT(lerr, OFFSET_PTR(st, 34 * 8));
    st_set(st, 34, 0);
    if lerr != 0 {
        discard_set(st, outsel, list_len(st, outsel));
        err_collect(st);
        list2_compact(st, lmark, lend);
        list2_compact(st, rmark2, rend2);
        st_set(st, 34, lerr);
        return 0;
    };
    let j: u64 = rmark2;
    while j < rend2 {
        let i: u64 = lmark;
        while i < lend {
            let xv: u64 = list_get(st, 2, i);
            let yv: u64 = list_get(st, 2, j);
            if kind == 20 {
                combine_binop(st, ast_get(st, ast, 3), xv, yv, 1);
            };
            if kind == 22 {
                let op: u64 = 0; LOAD64_AT(op, OFFSET_PTR(OFFSET_PTR(st, 1207963648), (ast * 4 + 2) * 8));
                let c: i64 = 0;
                if op >= 2 { c = cmp_values(st, xv, yv); };
                let keep: i32 = 0;
                if op == 0 && values_equal(st, xv, yv) != 0 { keep = 1; };
                if op == 1 && values_equal(st, xv, yv) == 0 { keep = 1; };
                if op == 2 && c > 0 { keep = 1; };
                if op == 3 && c >= 0 { keep = 1; };
                if op == 4 && c < 0 { keep = 1; };
                if op == 5 && c <= 0 { keep = 1; };
                list_push(st, 1, bool_node(st, keep));
            };
            if st_get(st, 34) != 0 {
                partials_set(st, pmark);
                list2_compact(st, lmark, lend);
                list2_compact(st, rmark2, rend2);
                return 0;
            };
            i = i + 1;
        }
        j = j + 1;
    }
    list2_compact(st, lmark, lend);
    list2_compact(st, rmark2, rend2);
    return transfer1(st, pmark, outsel);
}

fn eval_binop(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let fb: u64 = cont_push(st, 11);
    if fb == 4294967295 { return 0; };
    cont_set(st, fb, 2, ast);
    cont_set(st, fb, 3, val);
    cont_set(st, fb, 4, outsel);
    let r: i32 = drive_binop(st, fb);
    if r == 2 { return 2; };
    cont_pop(st, fb);
    return r;
}

'''
s = s[:old_start] + new + s[old_end:]
anchor = "        if tag == 10 { r = drive_closure(st, fb); };"
assert s.count(anchor) == 1, s.count(anchor)
s = s.replace(anchor, anchor + "\n        if tag == 11 { r = drive_binop(st, fb); };")
p.write_text(s)
print("patched ok")
