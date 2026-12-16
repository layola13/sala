#!/usr/bin/env python3
# muse 56118 pipe-spine explicit-stack patch (step 1 of pipe/def):
# replace eval_pipe5 + eval_pipe_chunked native LHS-spine recursion with
# scratch frame machines. Semantics mirrored per frame from the recursive
# versions (LHS segment collect, per-item RHS map, lerr/rerr precedence,
# discard ranges, list2/list3 compaction, chunked budget save/restore).
import hashlib

P = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq.sla"
src = open(P).read()

# --- chunked machine ---
cs = src.index("fn eval_pipe_chunked(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {")
ce = src.index("fn eval_reduce_chunked(st: ptr")
cold = src[cs:ce]
assert "budget_restore" in cold and "list3_compact" in cold

chunked_new = r'''fn cpipe_push(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let top: u64 = st_get(st, 17);
    if top + 20 > 8388608 { return runtime_err_msg(st, 64, 0, 0); };
    let k: u64 = 0;
    while k < 20 { sd64(scratch_buf(st), top + k, 0); k = k + 1; }
    sd64(scratch_buf(st), top + 1, ast);
    sd64(scratch_buf(st), top + 2, val);
    sd64(scratch_buf(st), top + 3, outsel);
    sd64(scratch_buf(st), top + 4, list_len(st, outsel));
    sd64(scratch_buf(st), top + 5, st_get(st, 54));
    sd64(scratch_buf(st), top + 7, 1024);
    st_set(st, 17, top + 20);
    return 1;
}

// Chunked pipe (muse 56118 explicit-stack): LHS spine frames on
// scratch; each frame runs the chunk loop of the recursive version.
// Frame: 0 stage, 1 ast, 2 val, 3 outsel, 4 omark, 5 lpstart,
// 6 skip, 7 chunk, 8 s_active, 9 s_mark, 10 s_n, 11 s_skip,
// 12 mark, 13 remaining, 14 items, 15 lerr, 16 i, 17 rerr.
fn eval_pipe_chunked(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let base: u64 = st_get(st, 17);
    if cpipe_push(st, ast, val, outsel) == 0 { st_set(st, 17, base); return 0; };
    let result: i32 = 1;
    while st_get(st, 17) > base {
        let fb: u64 = st_get(st, 17) - 20;
        let stage: u64 = scratch_get(st, fb);
        let fast: u64 = scratch_get(st, fb + 1);
        let fval: u64 = scratch_get(st, fb + 2);
        let fout: u64 = scratch_get(st, fb + 3);
        if stage == 0 {
            let s_active: u64 = st_get(st, 67);
            let s_mark: u64 = st_get(st, 68);
            let s_n: u64 = st_get(st, 69);
            let s_skip: u64 = st_get(st, 72);
            let chunk: u64 = scratch_get(st, fb + 7);
            let skip: u64 = scratch_get(st, fb + 6);
            let remaining: u64 = chunk;
            if s_n > list_len(st, 3) - s_mark && s_n - (list_len(st, 3) - s_mark) > remaining {
                remaining = s_n - (list_len(st, 3) - s_mark);
            };
            let mark: u64 = list_len(st, 3);
            sd64(scratch_buf(st), fb + 8, s_active);
            sd64(scratch_buf(st), fb + 9, s_mark);
            sd64(scratch_buf(st), fb + 10, s_n);
            sd64(scratch_buf(st), fb + 11, s_skip);
            sd64(scratch_buf(st), fb + 12, mark);
            sd64(scratch_buf(st), fb + 13, remaining);
            sd64(scratch_buf(st), fb, 1);
            st_set(st, 67, 1);
            st_set(st, 68, mark);
            st_set(st, 69, remaining);
            st_set(st, 70, 0);
            st_set(st, 72, skip);
            let lhs: u64 = ast_get(st, fast, 1);
            if ast_get(st, lhs, 0) == 5 {
                if cpipe_push(st, lhs, fval, 3) == 0 {
                    // err64 already set; stage1 captures it as lerr
                };
            };
            if ast_get(st, lhs, 0) != 5 {
                eval(st, lhs, fval, 3);
            };
            continue;
        };
        // stage 1: LHS done; capture error, map RHS over chunk items
        let mark1: u64 = scratch_get(st, fb + 12);
        let remaining1: u64 = scratch_get(st, fb + 13);
        let s_active1: u64 = scratch_get(st, fb + 8);
        let s_mark1: u64 = scratch_get(st, fb + 9);
        let s_n1: u64 = scratch_get(st, fb + 10);
        let s_skip1: u64 = scratch_get(st, fb + 11);
        let lpstart1: u64 = scratch_get(st, fb + 5);
        let lerr: u64 = st_get(st, 34);
        st_set(st, 34, 0);
        st_set(st, 53, 0);
        if lerr != 0 && st_get(st, 57) == 4 && st_get(st, 58) <= list_len(st, 3) && st_get(st, 58) >= mark1 {
            list_set_len(st, 3, st_get(st, 58));
        };
        let items: u64 = list_len(st, 3) - mark1;
        st_set(st, 67, s_active1);
        st_set(st, 68, mark1 + items);
        st_set(st, 69, s_n1 - (mark1 - s_mark1));
        st_set(st, 70, 0);
        st_set(st, 72, 0);
        let rerr: u64 = 0;
        let i: u64 = 0;
        while i < items {
            eval(st, ast_get(st, fast, 2), list_get(st, 3, mark1 + i), fout);
            if st_get(st, 34) != 0 { rerr = st_get(st, 34); i = items; continue; };
            i = i + 1;
        }
        list3_compact(st, mark1, mark1 + items);
        budget_restore(st, s_active1, s_mark1, s_n1, s_skip1);
        if rerr != 0 {
            st_set(st, 34, rerr);
            st_set(st, 17, fb);
            result = 0;
            continue;
        };
        if st_get(st, 70) != 0 {
            st_set(st, 17, fb);
            result = 1;
            continue;
        };
        if lerr != 0 {
            list_set_len(st, 1, lpstart1);
            st_set(st, 54, lpstart1);
            st_set(st, 55, lpstart1);
            st_set(st, 53, 0);
            st_set(st, 34, lerr);
            st_set(st, 17, fb);
            result = 0;
            continue;
        };
        if items < remaining1 {
            st_set(st, 17, fb);
            result = 1;
            continue;
        };
        sd64(scratch_buf(st), fb + 6, scratch_get(st, fb + 6) + items);
        let nchunk: u64 = scratch_get(st, fb + 7) * 2;
        if nchunk > 1048576 { nchunk = 1048576; };
        sd64(scratch_buf(st), fb + 7, nchunk);
        sd64(scratch_buf(st), fb, 0);
    }
    st_set(st, 17, base);
    return result;
}


'''
src = src[:cs] + chunked_new + src[ce:]

# --- plain pipe machine ---
ps = src.index("fn eval_pipe5(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {")
pe = src.index("fn eval_weight(st: ptr")
pold = src[ps:pe]
assert "eval_pipe_chunked" in pold and "discard_set" in pold

plain_new = r'''fn pipe_push(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let top: u64 = st_get(st, 17);
    if top + 12 > 8388608 { return runtime_err_msg(st, 64, 0, 0); };
    let k: u64 = 0;
    while k < 12 { sd64(scratch_buf(st), top + k, 0); k = k + 1; }
    sd64(scratch_buf(st), top + 1, ast);
    sd64(scratch_buf(st), top + 2, val);
    sd64(scratch_buf(st), top + 3, outsel);
    sd64(scratch_buf(st), top + 4, list_len(st, 2));
    sd64(scratch_buf(st), top + 7, st_get(st, 54));
    st_set(st, 17, top + 12);
    return 1;
}

// Pipe (muse 56118 explicit-stack): LHS spine frames on scratch.
// Frame: 0 stage, 1 ast, 2 val, 3 outsel, 4 mark, 5 end, 6 lerr,
// 7 lpstart, 8 omark, 9 i, 10 rerr. Stage 0 enters LHS (pushing a
// frame for a pipe LHS), stage 1 captures LHS results, stage 2 maps
// RHS per item and finishes with the recursive version's error
// precedence (lerr discards RHS outputs and wins over rerr).
fn eval_pipe5(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    if st_get(st, 67) != 0 { return eval_pipe_chunked(st, ast, val, outsel); };
    let base: u64 = st_get(st, 17);
    if pipe_push(st, ast, val, outsel) == 0 { st_set(st, 17, base); return 0; };
    let result: i32 = 1;
    while st_get(st, 17) > base {
        let fb: u64 = st_get(st, 17) - 12;
        let stage: u64 = scratch_get(st, fb);
        let fast: u64 = scratch_get(st, fb + 1);
        let fval: u64 = scratch_get(st, fb + 2);
        let fout: u64 = scratch_get(st, fb + 3);
        if stage == 0 {
            sd64(scratch_buf(st), fb, 1);
            let lhs: u64 = ast_get(st, fast, 1);
            if ast_get(st, lhs, 0) == 5 {
                pipe_push(st, lhs, fval, 2);
            };
            if ast_get(st, lhs, 0) != 5 {
                eval(st, lhs, fval, 2);
            };
            continue;
        };
        if stage == 1 {
            sd64(scratch_buf(st), fb + 5, list_len(st, 2));
            sd64(scratch_buf(st), fb + 6, st_get(st, 34));
            sd64(scratch_buf(st), fb + 7, st_get(st, 54));
            st_set(st, 34, 0);
            st_set(st, 53, 0);
            sd64(scratch_buf(st), fb + 8, list_len(st, fout));
            sd64(scratch_buf(st), fb + 9, scratch_get(st, fb + 4));
            sd64(scratch_buf(st), fb + 10, 0);
            sd64(scratch_buf(st), fb, 2);
            continue;
        };
        // stage 2: map RHS over LHS segment, then finish frame
        let mark: u64 = scratch_get(st, fb + 4);
        let end: u64 = scratch_get(st, fb + 5);
        let lerr: u64 = scratch_get(st, fb + 6);
        let lpstart: u64 = scratch_get(st, fb + 7);
        let omark: u64 = scratch_get(st, fb + 8);
        let rerr: u64 = 0;
        let i: u64 = mark;
        while i < end {
            eval(st, ast_get(st, fast, 2), list_get(st, 2, i), fout);
            if st_get(st, 34) != 0 { rerr = st_get(st, 34); i = end; continue; };
            i = i + 1;
        }
        st_set(st, 17, fb);
        if lerr != 0 {
            let dstart: u64 = omark;
            if fout == 2 { dstart = mark; };
            discard_set(st, fout, dstart);
        };
        list2_compact(st, mark, end);
        if lerr != 0 {
            list_set_len(st, 1, lpstart);
            st_set(st, 54, lpstart);
            st_set(st, 55, lpstart);
            st_set(st, 53, 2);
            st_set(st, 34, lerr);
            result = 0;
            continue;
        };
        if rerr != 0 {
            st_set(st, 34, rerr);
            result = 0;
            continue;
        };
        result = 1;
    }
    st_set(st, 17, base);
    return result;
}

'''
src = src[:ps] + plain_new + src[pe:]
open(P, "w").write(src)
print("patched sajq.sla md5", hashlib.md5(src.encode()).hexdigest(), "old_chunked", len(cold), "old_plain", len(pold))
