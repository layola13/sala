#!/usr/bin/env python3
# muse 56118 eval_seg explicit-stack patch: replace eval_seg + eval_seg_rec
# (native recursion per path segment) with a scratch worklist machine.
# Frame (4 slots in scratch above entry base slot17):
#   typ0 TASK: a=seg b=val c=outsel
#   typ1 CONT: a=mark b=bend (list2_compact [a,b) on completion/unwind)
# Semantics mirrored from the recursive version per seg kind
# (2/18 field, 3 index, 4 iterate, 28 computed, 27 slice), including
# opt skips, error collection paths and list2 compaction ranges.
import hashlib, sys

P = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq.sla"
src = open(P).read()
start = src.index("fn eval_seg(st: ptr, seg: u64, val: u64, outsel: u64) -> i32 {")
end = src.index("fn str_cmp_span(st: ptr")
old = src[start:end]
assert "eval_seg_rec" in old and "kind == 28" in old and "kind == 27" in old, "anchor mismatch"

new = r'''fn seg_push(st: ptr, typ: u64, a: u64, b: u64, c: u64) -> i32 {
    let top: u64 = st_get(st, 17);
    if top + 4 > 8388608 { return runtime_err_msg(st, 64, 0, 0); };
    sd64(scratch_buf(st), top, typ);
    sd64(scratch_buf(st), top + 1, a);
    sd64(scratch_buf(st), top + 2, b);
    sd64(scratch_buf(st), top + 3, c);
    st_set(st, 17, top + 4);
    return 1;
}

// Path-segment evaluation (muse 56118 explicit-stack): the segment
// chain is walked with a scratch worklist instead of native recursion,
// so path depth is bounded by scratch capacity, not the native stack
// or the former slot108 guard. Children are pushed in reverse order
// so outputs keep recursive DFS order; kind28/27 list2 segments are
// closed by CONT frames, including on error unwind (innermost first).
fn eval_seg(st: ptr, seg: u64, val: u64, outsel: u64) -> i32 {
    if st_get(st, 34) != 0 { return 0; };
    let base: u64 = st_get(st, 17);
    if seg_push(st, 0, seg, val, outsel) == 0 { st_set(st, 17, base); return 0; };
    let failed: u64 = 0;
    while st_get(st, 17) > base && failed == 0 {
        let top: u64 = st_get(st, 17) - 4;
        let ftyp: u64 = scratch_get(st, top);
        let fseg: u64 = scratch_get(st, top + 1);
        let fval: u64 = scratch_get(st, top + 2);
        let fout: u64 = scratch_get(st, top + 3);
        st_set(st, 17, top);
        if ftyp == 1 {
            list2_compact(st, fseg, fval);
            continue;
        };
        let kind: u64 = ast_get(st, fseg, 0);
        let opt: i32 = 0;
        if kind >= 32 {
            opt = 1;
            kind = kind - 32;
        };
        let next1: u64 = ast_get(st, fseg, 3);
        let t: u64 = node_get(st, fval, 0);
        if kind == 2 || kind == 18 {
            let name: ptr = ftext_ptr(st);
            let noff: u64 = ast_get(st, fseg, 1);
            let nlen: u64 = ast_get(st, fseg, 2);
            if kind == 18 { name = fstrs_buf(st); };
            name = OFFSET_PTR(name, noff);
            let res: u64 = st_get(st, 35);
            if t == 6 { res = obj_field(st, fval, name, nlen); };
            if t != 6 && t != 0 {
                if opt == 0 { runtime_err_msg(st, 0, t, 4); failed = 1; };
            };
            if failed == 0 && (t == 6 || t == 0) {
                if next1 == 0 {
                    if list_push(st, fout, res) == 0 { failed = 1; };
                };
                if next1 != 0 {
                    if seg_push(st, 0, next1 - 1, res, fout) == 0 { failed = 1; };
                };
            };
            continue;
        };
        if kind == 3 {
            let idx: u64 = ast_get(st, fseg, 1);
            let res3: u64 = st_get(st, 35);
            if t == 5 {
                let start3: u64 = node_get(st, fval, 1);
                let count3: u64 = node_get(st, fval, 2);
                let at3: u64 = idx;
                if idx > 9223372036854775807 { at3 = count3 - (0 - idx); };
                if idx <= 9223372036854775807 && idx < count3 {
                    res3 = ld64(childs_buf(st), start3 + idx);
                };
                if idx > 9223372036854775807 && (0 - idx) <= count3 && count3 > 0 {
                    res3 = ld64(childs_buf(st), start3 + at3);
                };
            };
            if t != 5 && t != 0 {
                if opt == 0 { runtime_err_msg(st, 0, t, 3); failed = 1; };
            };
            if failed == 0 && (t == 5 || t == 0) {
                if next1 == 0 {
                    if list_push(st, fout, res3) == 0 { failed = 1; };
                };
                if next1 != 0 {
                    if seg_push(st, 0, next1 - 1, res3, fout) == 0 { failed = 1; };
                };
            };
            continue;
        };
        if kind == 4 {
            if t == 5 || t == 6 {
                let start4: u64 = node_get(st, fval, 1);
                let count4: u64 = node_get(st, fval, 2);
                if next1 == 0 {
                    let i4: u64 = 0;
                    while i4 < count4 && failed == 0 {
                        let elem4: u64 = 0;
                        if t == 5 { elem4 = ld64(childs_buf(st), start4 + i4); };
                        if t == 6 { elem4 = ld64(pairs_buf(st), (start4 + i4) * 3 + 2); };
                        list_push(st, fout, elem4);
                        if st_get(st, 34) != 0 { failed = 1; };
                        i4 = i4 + 1;
                    }
                };
                if next1 != 0 {
                    let j4: u64 = 0;
                    while j4 < count4 && failed == 0 {
                        let idx4: u64 = count4 - 1 - j4;
                        let elem4b: u64 = 0;
                        if t == 5 { elem4b = ld64(childs_buf(st), start4 + idx4); };
                        if t == 6 { elem4b = ld64(pairs_buf(st), (start4 + idx4) * 3 + 2); };
                        if seg_push(st, 0, next1 - 1, elem4b, fout) == 0 { failed = 1; };
                        j4 = j4 + 1;
                    }
                };
            };
            if t != 5 && t != 6 {
                if opt == 0 { runtime_err_msg(st, 1, t, 0); failed = 1; };
            };
            continue;
        };
        if kind == 28 {
            let mark28: u64 = list_len(st, 2);
            eval(st, ast_get(st, fseg, 1), fval, 2);
            let end28: u64 = list_len(st, 2);
            let eerr28: u64 = st_get(st, 34);
            st_set(st, 34, 0);
            if eerr28 != 0 {
                discard_set(st, fout, list_len(st, fout));
                err_collect(st);
                list2_compact(st, mark28, end28);
                st_set(st, 34, eerr28);
                failed = 1;
                continue;
            };
            let i28: u64 = mark28;
            while i28 < end28 && failed == 0 {
                let r28: u64 = list_get(st, 2, i28);
                let rt28: u64 = node_get(st, r28, 0);
                let res28: u64 = st_get(st, 35);
                let app_err28: i32 = 0;
                if rt28 == 4 {
                    if t == 6 {
                        res28 = obj_field(st, fval, OFFSET_PTR(strs_buf(st), node_get(st, r28, 1)), node_get(st, r28, 2));
                    };
                    if t != 6 && t != 0 { app_err28 = 1; };
                };
                if rt28 == 3 {
                    if t == 5 {
                        let start28: u64 = node_get(st, fval, 1);
                        let count28: u64 = node_get(st, fval, 2);
                        let idx28: i64 = num_to_i64(num_bits_of(st, r28));
                        let at28: i64 = idx28;
                        if idx28 < 0 { at28 = (count28 as i64) + idx28; };
                        if at28 >= 0 && at28 < (count28 as i64) {
                            res28 = ld64(childs_buf(st), start28 + (at28 as u64));
                        };
                    };
                    if t != 5 && t != 0 { app_err28 = 1; };
                };
                if rt28 != 4 && rt28 != 3 { app_err28 = 1; };
                if app_err28 != 0 {
                    if opt != 0 {
                        i28 = i28 + 1;
                        continue;
                    };
                    list2_compact(st, mark28, list_len(st, 2));
                    runtime_err_msg(st, 0, t, rt28);
                    failed = 1;
                    continue;
                };
                list_push(st, 2, res28);
                i28 = i28 + 1;
            }
            if failed == 0 && st_get(st, 34) != 0 {
                list2_compact(st, mark28, list_len(st, 2));
                failed = 1;
            };
            if failed == 0 {
                let bend28: u64 = list_len(st, 2);
                if next1 == 0 {
                    let j28: u64 = end28;
                    while j28 < bend28 && failed == 0 {
                        list_push(st, fout, list_get(st, 2, j28));
                        if st_get(st, 34) != 0 { failed = 1; };
                        j28 = j28 + 1;
                    }
                    list2_compact(st, mark28, bend28);
                };
                if next1 != 0 {
                    if seg_push(st, 1, mark28, bend28, 0) == 0 {
                        list2_compact(st, mark28, bend28);
                        failed = 1;
                    };
                    if failed == 0 {
                        let k28: u64 = 0;
                        while end28 + k28 < bend28 && failed == 0 {
                            let idx28b: u64 = bend28 - 1 - k28;
                            if seg_push(st, 0, next1 - 1, list_get(st, 2, idx28b), fout) == 0 { failed = 1; };
                            k28 = k28 + 1;
                        }
                    };
                };
            };
            continue;
        };
        if kind == 27 {
            let lo1: u64 = ast_get(st, fseg, 1);
            let hi1: u64 = ast_get(st, fseg, 2);
            let lmark: u64 = list_len(st, 2);
            if lo1 != 0 { eval(st, lo1 - 1, fval, 2); };
            let lend: u64 = list_len(st, 2);
            let lerr: u64 = st_get(st, 34);
            st_set(st, 34, 0);
            if lerr != 0 {
                discard_set(st, fout, list_len(st, fout));
                err_collect(st);
                list2_compact(st, lmark, lend);
                st_set(st, 34, lerr);
                failed = 1;
                continue;
            };
            if lo1 != 0 && lend == lmark {
                list2_compact(st, lmark, lend);
                continue;
            };
            let hmark: u64 = list_len(st, 2);
            if hi1 != 0 { eval(st, hi1 - 1, fval, 2); };
            let hend: u64 = list_len(st, 2);
            let herr: u64 = st_get(st, 34);
            st_set(st, 34, 0);
            if herr != 0 {
                discard_set(st, fout, list_len(st, fout));
                err_collect(st);
                list2_compact(st, hmark, hend);
                list2_compact(st, lmark, lend);
                st_set(st, 34, herr);
                failed = 1;
                continue;
            };
            let len27: u64 = 0;
            if t == 5 { len27 = node_get(st, fval, 2); };
            if t == 4 { len27 = cp_count(st, node_get(st, fval, 1), node_get(st, fval, 2)); };
            let nlo: u64 = 1;
            if lo1 != 0 { nlo = lend - lmark; };
            let nhi: u64 = 1;
            if hi1 != 0 { nhi = hend - hmark; };
            let li: u64 = 0;
            while li < nlo && failed == 0 {
                let hj: u64 = 0;
                while hj < nhi && failed == 0 {
                    let res27: u64 = st_get(st, 35);
                    if t == 5 || t == 4 {
                        let loi: u64 = 0;
                        if lo1 != 0 {
                            loi = slice_bound(st, list_get(st, 2, lmark + li), len27, 0, 0);
                        };
                        let hii: u64 = len27;
                        if st_get(st, 34) == 0 && hi1 != 0 {
                            hii = slice_bound(st, list_get(st, 2, hmark + hj), len27, len27, 1);
                        };
                        if st_get(st, 34) == 0 {
                            res27 = slice_apply(st, fval, loi, hii);
                        };
                    };
                    if t != 0 && t != 5 && t != 4 { runtime_err_msg(st, 2, t, 0); };
                    if st_get(st, 34) != 0 {
                        st_set(st, 34, 0);
                        if opt != 0 {
                            st_set(st, 56, 0);
                            hj = hj + 1;
                            continue;
                        };
                        list2_compact(st, lmark, list_len(st, 2));
                        runtime_err(st);
                        failed = 1;
                        continue;
                    };
                    list_push(st, 2, res27);
                    hj = hj + 1;
                }
                li = li + 1;
            }
            if failed == 0 && st_get(st, 34) != 0 {
                list2_compact(st, lmark, list_len(st, 2));
                failed = 1;
            };
            if failed == 0 {
                let bend27: u64 = list_len(st, 2);
                if next1 == 0 {
                    let j27: u64 = hend;
                    while j27 < bend27 && failed == 0 {
                        list_push(st, fout, list_get(st, 2, j27));
                        if st_get(st, 34) != 0 { failed = 1; };
                        j27 = j27 + 1;
                    }
                    list2_compact(st, lmark, bend27);
                };
                if next1 != 0 {
                    if seg_push(st, 1, lmark, bend27, 0) == 0 {
                        list2_compact(st, lmark, bend27);
                        failed = 1;
                    };
                    if failed == 0 {
                        let k27: u64 = 0;
                        while hend + k27 < bend27 && failed == 0 {
                            let idx27b: u64 = bend27 - 1 - k27;
                            if seg_push(st, 0, next1 - 1, list_get(st, 2, idx27b), fout) == 0 { failed = 1; };
                            k27 = k27 + 1;
                        }
                    };
                };
            };
            continue;
        };
        runtime_err(st);
        failed = 1;
    }
    while st_get(st, 17) > base {
        let top2: u64 = st_get(st, 17) - 4;
        let ftyp2: u64 = scratch_get(st, top2);
        let fa2: u64 = scratch_get(st, top2 + 1);
        let fb2: u64 = scratch_get(st, top2 + 2);
        st_set(st, 17, top2);
        if ftyp2 == 1 { list2_compact(st, fa2, fb2); };
    }
    st_set(st, 17, base);
    if failed != 0 { return 0; };
    return 1;
}

'''

out = src[:start] + new + src[end:]
open(P, "w").write(out)
print("patched sajq.sla md5", hashlib.md5(out.encode()).hexdigest(), "old_seg_chars", len(old), "new_seg_chars", len(new))
