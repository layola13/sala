#!/usr/bin/env python3
# muse 56118 ewd next segment: frame-ize object construction (tags 12/13).
# build_obj/build_obj_pair_value recursed natively and eval'd key/value
# filters without susp_perm, so defcalls inside value filters billed
# native weighted depth and obj-wrap stopped at 4019 vs GT 4095.
# Semantics copied 1:1: pair cartesian order, key/value list2 ranges,
# error paths (discard + err_collect + compactions), scratch pair
# triples, dedupe on emit, kind10 transfer.
import pathlib
p = pathlib.Path("sajq.sla")
s = p.read_text()
old_start = s.index("fn build_obj_pair_value(st: ptr")
old_end = s.index("// Recurse (..): preorder walk", old_start)
new = '''// Obj pair frame (tag 13): one frame per pair level of object
// construction. Fields: 2 pair_start, 3 val, 4 outsel, 5 pair_idx,
// 6 pair_count, 7 mark, 8 kmark, 9 kend, 10 ki, 11 koff, 12 klen,
// 13 filt, 14 lmark, 15 lend, 16 i, 17 key_mode (1 = computed key).
// Stages: 0 enter, 1 key capture, 6 key loop, 3 value capture,
// 4 value loop, 5 after child pair frame.
fn drive_obj_pair(st: ptr, fb: u64) -> i32 {
    let pair_start: u64 = cont_get(st, fb, 2);
    let val: u64 = cont_get(st, fb, 3);
    let outsel: u64 = cont_get(st, fb, 4);
    let pair_idx: u64 = cont_get(st, fb, 5);
    let pair_count: u64 = cont_get(st, fb, 6);
    let mark: u64 = cont_get(st, fb, 7);
    let stage: u64 = cont_get(st, fb, 1);
    if stage == 0 {
        if pair_idx >= pair_count {
            let start: u64 = 0; LOAD64_AT(start, OFFSET_PTR(st, 11 * 8));
            if start + pair_count > 8388608 { return cap_err(st); };
            let i: u64 = 0;
            while i < pair_count {
                sd64(pairs_buf(st), (start + i) * 3, scratch_get(st, mark + i * 3));
                sd64(pairs_buf(st), (start + i) * 3 + 1, scratch_get(st, mark + i * 3 + 1));
                sd64(pairs_buf(st), (start + i) * 3 + 2, scratch_get(st, mark + i * 3 + 2));
                i = i + 1;
            }
            st_set(st, 11, start + pair_count);
            let uniq: u64 = dedupe_pairs(st, start, pair_count);
            st_set(st, 11, start + uniq);
            let obj: u64 = node_new(st, 6, start, uniq, 0);
            return list_push(st, outsel, obj);
        };
        let ap: u64 = pair_start + pair_idx;
        let key_off: u64 = ld64(astpairs_buf(st), ap * 4);
        let key_len: u64 = ld64(astpairs_buf(st), ap * 4 + 1);
        let key_src: u64 = ld64(astpairs_buf(st), ap * 4 + 2);
        cont_set(st, fb, 13, ld64(astpairs_buf(st), ap * 4 + 3));
        if key_src == 2 {
            // Interp or computed key: the key filter is a collecting
            // generator; each value must be a string.
            cont_set(st, fb, 17, 1);
            cont_set(st, fb, 8, list_len(st, 2));
            cont_set(st, fb, 10, list_len(st, 2));
            cont_set(st, fb, 1, 1);
            susp_perm(st);
            let rk: i32 = eval(st, key_off, val, 2);
            if rk == 2 { return 2; };
            stage = 1;
        } else {
            let ksrc: ptr = ftext_ptr(st);
            if key_src != 0 { ksrc = fstrs_buf(st); };
            ksrc = OFFSET_PTR(ksrc, key_off);
            let koff0: u64 = 0; LOAD64_AT(koff0, OFFSET_PTR(st, 14 * 8));
            strs_span(st, ksrc, key_len);
            if st_get(st, 34) != 0 { return 0; };
            cont_set(st, fb, 11, koff0);
            cont_set(st, fb, 12, key_len);
            cont_set(st, fb, 17, 0);
            stage = 3;
            cont_set(st, fb, 14, list_len(st, 2));
            cont_set(st, fb, 1, 3);
            susp_perm(st);
            let rv0: i32 = eval(st, cont_get(st, fb, 13), val, 2);
            if rv0 == 2 { return 2; };
        };
    };
    if stage == 1 {
        let kmark: u64 = cont_get(st, fb, 8);
        let kend: u64 = list_len(st, 2);
        cont_set(st, fb, 9, kend);
        let kerr: u64 = 0; LOAD64_AT(kerr, OFFSET_PTR(st, 34 * 8));
        st_set(st, 34, 0);
        if kerr != 0 {
            discard_set(st, outsel, list_len(st, outsel));
            err_collect(st);
            list2_compact(st, kmark, kend);
            st_set(st, 34, kerr);
            return 0;
        };
        stage = 6;
    };
    // Key/value loop region (stages 6/3/4/5). Computed keys iterate
    // here; a single static key runs the value loop once.
    let again: u64 = 1;
    while again == 1 {
        again = 0;
        if stage == 6 {
            let kmark6: u64 = cont_get(st, fb, 8);
            let kend6: u64 = cont_get(st, fb, 9);
            let ki6: u64 = cont_get(st, fb, 10);
            if ki6 >= kend6 {
                list2_compact(st, kmark6, kend6);
                return 1;
            };
            let kv: u64 = list_get(st, 2, ki6);
            if node_get(st, kv, 0) != 4 {
                runtime_err_msg(st, 13, 0, 0);
                discard_set(st, outsel, list_len(st, outsel));
                err_collect(st);
                list2_compact(st, kmark6, kend6);
                return 0;
            };
            cont_set(st, fb, 11, node_get(st, kv, 1));
            cont_set(st, fb, 12, node_get(st, kv, 2));
            stage = 3;
            cont_set(st, fb, 14, list_len(st, 2));
            cont_set(st, fb, 1, 3);
            susp_perm(st);
            let rv6: i32 = eval(st, cont_get(st, fb, 13), val, 2);
            if rv6 == 2 { return 2; };
        };
        if stage == 3 {
            let lmark3: u64 = cont_get(st, fb, 14);
            let lend3: u64 = list_len(st, 2);
            cont_set(st, fb, 15, lend3);
            cont_set(st, fb, 16, lmark3);
            let ferr: u64 = 0; LOAD64_AT(ferr, OFFSET_PTR(st, 34 * 8));
            st_set(st, 34, 0);
            if ferr != 0 {
                discard_set(st, outsel, list_len(st, outsel));
                err_collect(st);
                list2_compact(st, lmark3, lend3);
                if cont_get(st, fb, 17) == 1 {
                    list2_compact(st, cont_get(st, fb, 8), cont_get(st, fb, 9));
                };
                st_set(st, 34, ferr);
                return 0;
            };
            stage = 4;
        };
        // Value loop (stages 4/5): for each value output, push the
        // pair triple and drive the child pair frame.
        let lmark: u64 = cont_get(st, fb, 14);
        let lend: u64 = cont_get(st, fb, 15);
        let i: u64 = cont_get(st, fb, 16);
        while i < lend {
            if stage == 4 {
                scratch_push(st, cont_get(st, fb, 11));
                scratch_push(st, cont_get(st, fb, 12));
                scratch_push(st, list_get(st, 2, i));
                let cfb: u64 = cont_push(st, 13);
                if cfb == 4294967295 {
                    st_set(st, 17, st_get(st, 17) - 3);
                    discard_set(st, outsel, list_len(st, outsel));
                    err_collect(st);
                    list2_compact(st, lmark, lend);
                    if cont_get(st, fb, 17) == 1 {
                        list2_compact(st, cont_get(st, fb, 8), cont_get(st, fb, 9));
                    };
                    return 0;
                };
                cont_set(st, cfb, 2, pair_start);
                cont_set(st, cfb, 3, val);
                cont_set(st, cfb, 4, outsel);
                cont_set(st, cfb, 5, pair_idx + 1);
                cont_set(st, cfb, 6, pair_count);
                cont_set(st, cfb, 7, mark);
                cont_set(st, fb, 1, 5);
                let rc: i32 = drive_obj_pair(st, cfb);
                if rc == 2 { return 2; };
                cont_pop(st, cfb);
                stage = 5;
            };
            // Stage 5: child pair frame finished (inline or resumed).
            st_set(st, 17, st_get(st, 17) - 3);
            if st_get(st, 34) != 0 {
                discard_set(st, outsel, list_len(st, outsel));
                err_collect(st);
                list2_compact(st, lmark, lend);
                if cont_get(st, fb, 17) == 1 {
                    list2_compact(st, cont_get(st, fb, 8), cont_get(st, fb, 9));
                };
                return 0;
            };
            i = i + 1;
            cont_set(st, fb, 16, i);
            stage = 4;
            cont_set(st, fb, 1, 4);
        }
        list2_compact(st, lmark, lend);
        if cont_get(st, fb, 17) == 1 {
            cont_set(st, fb, 10, cont_get(st, fb, 10) + 1);
            stage = 6;
            cont_set(st, fb, 1, 6);
            again = 1;
        };
    }
    return 1;
}

// Obj frame (tag 12): kind10 wrapper. Fields: 5 mark, 6 tmark,
// 7 child_r. Stages: 0 drive pair frames, 1 transfer to outsel.
fn drive_obj(st: ptr, fb: u64) -> i32 {
    let ast: u64 = cont_get(st, fb, 2);
    let val: u64 = cont_get(st, fb, 3);
    let outsel: u64 = cont_get(st, fb, 4);
    let stage: u64 = cont_get(st, fb, 1);
    let resumed: u64 = 0;
    if stage == 1 { resumed = 1; };
    if stage == 0 {
        let mark: u64 = 0; LOAD64_AT(mark, OFFSET_PTR(st, 17 * 8));
        cont_set(st, fb, 5, mark);
        cont_set(st, fb, 6, list_len(st, 2));
        let cfb: u64 = cont_push(st, 13);
        if cfb == 4294967295 {
            cont_set(st, fb, 7, 0);
            stage = 1;
        } else {
            cont_set(st, cfb, 2, ast_get(st, ast, 1));
            cont_set(st, cfb, 3, val);
            cont_set(st, cfb, 4, 2);
            cont_set(st, cfb, 5, 0);
            cont_set(st, cfb, 6, ast_get(st, ast, 2));
            cont_set(st, cfb, 7, mark);
            cont_set(st, fb, 1, 1);
            let rc: i32 = drive_obj_pair(st, cfb);
            if rc == 2 { return 2; };
            cont_pop(st, cfb);
            cont_set(st, fb, 7, rc as u64);
            stage = 1;
        };
    };
    let mark1: u64 = cont_get(st, fb, 5);
    let tmark: u64 = cont_get(st, fb, 6);
    let cr: u64 = cont_get(st, fb, 7);
    if resumed == 1 { cr = st_get(st, 133); };
    st_set(st, 17, mark1);
    if cr == 0 {
        discard_set(st, outsel, list_len(st, outsel));
        list_set_len(st, 2, tmark);
        return 0;
    };
    let tend: u64 = list_len(st, 2);
    if outsel == 2 { return 1; };
    let ti: u64 = tmark;
    while ti < tend {
        if list_push(st, outsel, list_get(st, 2, ti)) == 0 { return 0; };
        ti = ti + 1;
    }
    list_set_len(st, 2, tmark);
    return 1;
}

fn eval_obj10(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let fb: u64 = cont_push(st, 12);
    if fb == 4294967295 { return 0; };
    cont_set(st, fb, 2, ast);
    cont_set(st, fb, 3, val);
    cont_set(st, fb, 4, outsel);
    let r: i32 = drive_obj(st, fb);
    if r == 2 { return 2; };
    cont_pop(st, fb);
    return r;
}

'''
s = s[:old_start] + new + s[old_end:]
# kind10 dispatch -> eval_obj10 (anchor on the build_obj call site;
# a bare kind==10 prefix would also match kind==100)
k_anchor = "        let r: i32 = build_obj(st, ast_get(st, ast, 1), 0, ast_get(st, ast, 2), val, 2, mark);"
assert s.count(k_anchor) == 1, s.count(k_anchor)
k_start = s.rindex("    if kind == 10 {", 0, s.index(k_anchor))
k_end = s.index("    if kind == 11 {", s.index(k_anchor))
s = s[:k_start] + "    if kind == 10 { return eval_obj10(st, ast, val, outsel); };\n" + s[k_end:]
anchor = "        if tag == 11 { r = drive_binop(st, fb); };"
assert s.count(anchor) == 1, s.count(anchor)
s = s.replace(anchor, anchor + "\n        if tag == 12 { r = drive_obj(st, fb); };\n        if tag == 13 { r = drive_obj_pair(st, fb); };")
assert "build_obj" not in s, "build_obj remains"
p.write_text(s)
print("patched ok")
