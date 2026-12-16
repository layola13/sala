#!/usr/bin/env python3
# muse 56118 walk explicit-stack patch: replace eval_walk + eval_walk_inner
# (native recursion per container level) with a scratch post-order frame
# stack. Frame (12 slots):
#   0 typ (1 array, 2 object)  1 val  2 outsel  3 idx  4 mark/rmark
#   5 kmark  6 lp0  7 ps  8 cnt  9 emark  10 pending  11 childidx
# Semantics mirrored from the recursive version: arrays collect all child
# walk outputs into the rebuilt array; objects keep the first output per
# child; f is applied via eval after rebuild; child errors unwind through
# collect_fail (objects also restore list1 partials slots 54/55/53).
import hashlib

P = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq.sla"
src = open(P).read()
start = src.index("fn eval_walk(st: ptr, f: u64, val: u64, outsel: u64) -> i32 {")
end = src.index("fn path_emit(st: ptr")
old = src[start:end]
assert "eval_walk_inner" in old and "arr_from_list2" in old, "anchor mismatch"

new = r'''fn walk_push(st: ptr, val: u64, outsel: u64) -> i32 {
    let t: u64 = node_get(st, val, 0);
    let top: u64 = st_get(st, 17);
    if top + 12 > 8388608 { return runtime_err_msg(st, 64, 0, 0); };
    if t == 5 {
        sd64(scratch_buf(st), top, 1);
        sd64(scratch_buf(st), top + 1, val);
        sd64(scratch_buf(st), top + 2, outsel);
        sd64(scratch_buf(st), top + 3, 0);
        sd64(scratch_buf(st), top + 4, list_len(st, 2));
        sd64(scratch_buf(st), top + 5, 0);
        sd64(scratch_buf(st), top + 6, 0);
        sd64(scratch_buf(st), top + 7, node_get(st, val, 1));
        sd64(scratch_buf(st), top + 8, node_get(st, val, 2));
        sd64(scratch_buf(st), top + 9, 0);
        sd64(scratch_buf(st), top + 10, 0);
        sd64(scratch_buf(st), top + 11, 0);
        st_set(st, 17, top + 12);
        return 1;
    };
    if t == 6 {
        sd64(scratch_buf(st), top, 2);
        sd64(scratch_buf(st), top + 1, val);
        sd64(scratch_buf(st), top + 2, outsel);
        sd64(scratch_buf(st), top + 3, 0);
        sd64(scratch_buf(st), top + 4, list_len(st, 2));
        sd64(scratch_buf(st), top + 5, list_len(st, 1));
        sd64(scratch_buf(st), top + 6, st_get(st, 54));
        sd64(scratch_buf(st), top + 7, node_get(st, val, 1));
        sd64(scratch_buf(st), top + 8, node_get(st, val, 2));
        sd64(scratch_buf(st), top + 9, 0);
        sd64(scratch_buf(st), top + 10, 0);
        sd64(scratch_buf(st), top + 11, 0);
        st_set(st, 17, top + 12);
        return 1;
    };
    return 0;
}

// walk(f) (muse 56118 explicit-stack): post-order traversal on a
// scratch frame stack; depth bounded by scratch capacity instead of
// the native stack or the former slot111 guard.
fn eval_walk(st: ptr, f: u64, val: u64, outsel: u64) -> i32 {
    if st_get(st, 34) != 0 { return 0; };
    let t0: u64 = node_get(st, val, 0);
    if t0 != 5 && t0 != 6 { return eval(st, f, val, outsel); };
    let base: u64 = st_get(st, 17);
    if walk_push(st, val, outsel) == 0 { st_set(st, 17, base); return 0; };
    let failed: u64 = 0;
    while st_get(st, 17) > base && failed == 0 {
        let fb: u64 = st_get(st, 17) - 12;
        let ftyp: u64 = scratch_get(st, fb);
        let fval: u64 = scratch_get(st, fb + 1);
        let fout: u64 = scratch_get(st, fb + 2);
        let fidx: u64 = scratch_get(st, fb + 3);
        let fmark: u64 = scratch_get(st, fb + 4);
        let fcnt: u64 = scratch_get(st, fb + 8);
        if ftyp == 1 {
            if fidx < fcnt {
                let child: u64 = elem_at(st, fval, fidx);
                sd64(scratch_buf(st), fb + 3, fidx + 1);
                let ct: u64 = node_get(st, child, 0);
                if ct == 5 || ct == 6 {
                    if walk_push(st, child, 2) == 0 { failed = 1; };
                };
                if ct != 5 && ct != 6 {
                    eval(st, f, child, 2);
                    if st_get(st, 34) != 0 { failed = 1; };
                };
                continue;
            };
            st_set(st, 17, fb);
            let arr: u64 = arr_from_list2(st, fmark, list_len(st, 2));
            list_set_len(st, 2, fmark);
            if st_get(st, 34) != 0 { failed = 1; };
            if failed == 0 {
                eval(st, f, arr, fout);
                if st_get(st, 34) != 0 { failed = 1; };
            };
            continue;
        };
        // object frame
        let fkmark: u64 = scratch_get(st, fb + 5);
        let flp0: u64 = scratch_get(st, fb + 6);
        let fps: u64 = scratch_get(st, fb + 7);
        let femark: u64 = scratch_get(st, fb + 9);
        let fpend: u64 = scratch_get(st, fb + 10);
        let fchild: u64 = scratch_get(st, fb + 11);
        if fpend != 0 {
            sd64(scratch_buf(st), fb + 10, 0);
            if list_len(st, 2) > femark {
                let first: u64 = list_get(st, 2, femark);
                list_set_len(st, 2, femark);
                if list_push(st, 2, first) == 0 || list_push(st, 1, fchild) == 0 {
                    list_set_len(st, 2, fmark);
                    list_set_len(st, 1, fkmark);
                    st_set(st, 17, fb);
                    failed = 1;
                };
            };
            continue;
        };
        if fidx < fcnt {
            let child2: u64 = elem_at(st, fval, fidx);
            sd64(scratch_buf(st), fb + 9, list_len(st, 2));
            sd64(scratch_buf(st), fb + 11, fidx);
            sd64(scratch_buf(st), fb + 3, fidx + 1);
            sd64(scratch_buf(st), fb + 10, 1);
            let ct2: u64 = node_get(st, child2, 0);
            if ct2 == 5 || ct2 == 6 {
                if walk_push(st, child2, 2) == 0 { failed = 1; };
            };
            if ct2 != 5 && ct2 != 6 {
                eval(st, f, child2, 2);
                if st_get(st, 34) != 0 { failed = 1; };
            };
            continue;
        };
        st_set(st, 17, fb);
        let kept: u64 = list_len(st, 1) - fkmark;
        let pstart: u64 = st_get(st, 11);
        let j: u64 = 0;
        let pairfail: u64 = 0;
        while j < kept && pairfail == 0 {
            let pi: u64 = list_get(st, 1, fkmark + j);
            if pair_push2(st, ld64(pairs_buf(st), (fps + pi) * 3), ld64(pairs_buf(st), (fps + pi) * 3 + 1), list_get(st, 2, fmark + j)) == 0 {
                list_set_len(st, 2, fmark);
                list_set_len(st, 1, fkmark);
                pairfail = 1;
            };
            j = j + 1;
        }
        if pairfail != 0 { failed = 1; };
        if pairfail == 0 {
            let obj: u64 = node_new(st, 6, pstart, kept, 0);
            list_set_len(st, 2, fmark);
            list_set_len(st, 1, fkmark);
            if st_get(st, 34) != 0 { failed = 1; };
            if failed == 0 {
                eval(st, f, obj, fout);
                if st_get(st, 34) != 0 { failed = 1; };
            };
        };
    }
    while st_get(st, 17) > base {
        let fb2: u64 = st_get(st, 17) - 12;
        let ftyp2: u64 = scratch_get(st, fb2);
        let fout2: u64 = scratch_get(st, fb2 + 2);
        let fmark2: u64 = scratch_get(st, fb2 + 4);
        let flp02: u64 = scratch_get(st, fb2 + 6);
        st_set(st, 17, fb2);
        collect_fail(st, fout2, fmark2);
        if ftyp2 == 2 {
            list_set_len(st, 1, flp02);
            st_set(st, 54, flp02);
            st_set(st, 55, flp02);
            st_set(st, 53, 2);
        };
    }
    st_set(st, 17, base);
    if failed != 0 { return 0; };
    return 1;
}


'''

out = src[:start] + new + src[end:]
open(P, "w").write(out)
print("patched sajq.sla md5", hashlib.md5(out.encode()).hexdigest(), "old_walk_chars", len(old), "new_walk_chars", len(new))
