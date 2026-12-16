#!/usr/bin/env python3
# muse 56118 def explicit-stack patch: tail-call trampoline for the
# defcall cycle + GT frame billing (live frames: defcall +1, closure
# invocation +1, cap 4096; pinned in /tmp/def-billing-56118.out).
#
# Protocol: eval() carries a suspension permission (slot131 for the
# next eval, slot132 for the current eval). Tail-transparent
# constructs (pipe, chunked pipe, if, try, bind, comma, alt, opt,
# closure call, params) push a 32-word continuation frame on the
# downward cont stack (slot138 pointer into scratch tail) BEFORE the
# suspendable eval and run a drive state machine shared by the
# inline entry and machine resume. eval_defcall with permission
# reserves its frame charge, records a pending call (slots 134-137)
# and returns 2; the unwind leaves cont frames in resume order.
# def_drive pushes the def frame on top, drives frames until the
# cont stack returns to its base. Without permission eval_defcall
# drives the machine inline (nested base), so non-tail contexts
# keep native semantics with heap-bounded def depth per call chain
# segment. Return 2 always implies slot34 == 0.
import hashlib

P = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq.sla"
src = open(P).read()

# ---------- 1. eval() permission plumbing ----------
old_eval = """fn eval(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    if st_get(st, 114) != 0 && st_get(st, 102) >= st_get(st, 114) { return runtime_err_msg(st, 64, 0, 0); };
    if st_get(st, 119) != 0 && st_get(st, 118) >= st_get(st, 119) { return runtime_err_msg(st, 64, 0, 0); };
    let w: u64 = eval_weight(st, ast);
    st_set(st, 102, st_get(st, 102) + 1);
    st_set(st, 118, st_get(st, 118) + w);
    let r: i32 = eval_rec(st, ast, val, outsel);
    st_set(st, 118, st_get(st, 118) - w);
    st_set(st, 102, st_get(st, 102) - 1);
    return r;
}"""
new_eval = """fn eval(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    if st_get(st, 114) != 0 && st_get(st, 102) >= st_get(st, 114) { return runtime_err_msg(st, 64, 0, 0); };
    if st_get(st, 119) != 0 && st_get(st, 118) >= st_get(st, 119) { return runtime_err_msg(st, 64, 0, 0); };
    let perm: u64 = st_get(st, 131);
    st_set(st, 131, 0);
    let save_perm: u64 = st_get(st, 132);
    st_set(st, 132, perm);
    let w: u64 = eval_weight(st, ast);
    st_set(st, 102, st_get(st, 102) + 1);
    st_set(st, 118, st_get(st, 118) + w);
    let r: i32 = eval_rec(st, ast, val, outsel);
    st_set(st, 118, st_get(st, 118) - w);
    st_set(st, 102, st_get(st, 102) - 1);
    st_set(st, 132, save_perm);
    return r;
}

// Suspension permission for a tail eval from a continuation drive:
// propagate the current eval's permission (slot132). def_drive
// grants permission (slot132 = 1) to the drives it runs; eval()
// resets slot131 at entry, so non-transparent constructs break the
// chain and their sub-evals run defcalls inline.
fn susp_perm(st: ptr) -> i32 {
    st_set(st, 131, st_get(st, 132));
    return 0;
}"""
assert old_eval in src
src = src.replace(old_eval, new_eval)

# ---------- 2. cont infrastructure + params machine + defcall ----------
ps = src.index("fn eval_call_params(st: ptr")
pe = src.index("// ---- Segment-two step2: generator control")
pold = src[ps:pe]
assert "eval_defcall" in pold and "env_push" in pold

params_new = r'''// ---- muse 56118 def trampoline: continuation frames ----
// Cont frames are 32 words on the scratch tail, growing down from
// 8388608 (slot138 = stack pointer, frame at [cp, cp+32)).
// Tags: 1 params, 2 pipe, 3 cpipe, 4 if, 5 try, 6 bind, 7 comma,
// 8 alt, 9 opt, 10 closure. Field 0 tag, 1 stage, 2 ast, 3 val,
// 4 outsel; kind fields from 5.
fn cont_push(st: ptr, tag: u64) -> u64 {
    let cp: u64 = st_get(st, 138);
    if cp < st_get(st, 17) + 1056 { runtime_err_msg(st, 64, 0, 0); return 4294967295; };
    let fb: u64 = cp - 32;
    let k: u64 = 0;
    while k < 32 { sd64(scratch_buf(st), fb + k, 0); k = k + 1; }
    sd64(scratch_buf(st), fb, tag);
    st_set(st, 138, fb);
    return fb;
}

fn cont_get(st: ptr, fb: u64, i: u64) -> u64 { return scratch_get(st, fb + i); }

fn cont_set(st: ptr, fb: u64, i: u64, v: u64) -> i32 { return sd64(scratch_buf(st), fb + i, v); }

fn cont_pop(st: ptr, fb: u64) -> i32 { return st_set(st, 138, fb + 32); }

// Params frame fields: 5 idx, 6 caller_head, 7 body_head, 8 is_def,
// 9 saved59, 10 saved60, 11 saved63, 12 saved64, 13 mark, 14 end,
// 15 i, 16 save_cnt, 17 r, 18 pcount, 19 defrec.
// Stages: 0 enter, 1 arg-awaiting, 2 loop, 3 after-child, 4 body.
fn params_finish(st: ptr, fb: u64, r: i32) -> i32 {
    if cont_get(st, fb, 8) != 0 {
        st_set(st, 59, cont_get(st, fb, 9));
        st_set(st, 60, cont_get(st, fb, 10));
        st_set(st, 63, cont_get(st, fb, 11));
        st_set(st, 64, cont_get(st, fb, 12));
        st_set(st, 65, st_get(st, 65) - 1);
    };
    return r;
}

fn drive_params(st: ptr, fb: u64) -> i32 {
    let ast: u64 = cont_get(st, fb, 2);
    let val: u64 = cont_get(st, fb, 3);
    let outsel: u64 = cont_get(st, fb, 4);
    let stage: u64 = cont_get(st, fb, 1);
    if stage == 4 { return params_finish(st, fb, st_get(st, 133) as i32); };
    if stage == 3 {
        st_set(st, 60, cont_get(st, fb, 16));
        let cr: i32 = st_get(st, 133) as i32;
        let idx3: u64 = cont_get(st, fb, 5);
        let defrec3: u64 = cont_get(st, fb, 19);
        let pstart3: u64 = ld64(defs_buf(st), defrec3 * 8 + 4);
        let pdollar3: u64 = ld64(astpairs_buf(st), (pstart3 + idx3) * 4 + 2);
        if pdollar3 == 0 { return params_finish(st, fb, cr); };
        cont_set(st, fb, 17, cr as u64);
        if cr == 0 {
            list2_compact(st, cont_get(st, fb, 13), cont_get(st, fb, 14));
            return params_finish(st, fb, 0);
        };
        cont_set(st, fb, 15, cont_get(st, fb, 15) + 1);
        cont_set(st, fb, 1, 2);
        stage = 2;
    };
    if stage == 1 {
        let mark1: u64 = cont_get(st, fb, 13);
        let end1: u64 = list_len(st, 2);
        cont_set(st, fb, 14, end1);
        let aerr1: u64 = st_get(st, 34);
        st_set(st, 34, 0);
        if aerr1 != 0 {
            discard_set(st, outsel, list_len(st, outsel));
            err_collect(st);
            list2_compact(st, mark1, end1);
            st_set(st, 34, aerr1);
            return params_finish(st, fb, 0);
        };
        cont_set(st, fb, 15, mark1);
        cont_set(st, fb, 17, 1);
        cont_set(st, fb, 1, 2);
        stage = 2;
    };
    if stage == 2 {
        let idx2: u64 = cont_get(st, fb, 5);
        let defrec2: u64 = cont_get(st, fb, 19);
        let pstart2: u64 = ld64(defs_buf(st), defrec2 * 8 + 4);
        let pslot2: u64 = ld64(astpairs_buf(st), (pstart2 + idx2) * 4 + 3);
        let end2: u64 = cont_get(st, fb, 14);
        let i2: u64 = cont_get(st, fb, 15);
        if i2 >= end2 {
            list2_compact(st, cont_get(st, fb, 13), end2);
            return params_finish(st, fb, cont_get(st, fb, 17) as i32);
        };
        let save_cnt2: u64 = st_get(st, 60);
        let nh2: u64 = env_push(st, pslot2, list_get(st, 2, i2), 0, cont_get(st, fb, 7));
        if st_get(st, 34) != 0 {
            st_set(st, 60, save_cnt2);
            list2_compact(st, cont_get(st, fb, 13), end2);
            return params_finish(st, fb, 0);
        };
        cont_set(st, fb, 16, save_cnt2);
        let cfb2: u64 = cont_push(st, 1);
        if cfb2 == 4294967295 {
            st_set(st, 60, save_cnt2);
            list2_compact(st, cont_get(st, fb, 13), end2);
            return params_finish(st, fb, 0);
        };
        cont_set(st, cfb2, 2, ast);
        cont_set(st, cfb2, 3, val);
        cont_set(st, cfb2, 4, outsel);
        cont_set(st, cfb2, 5, idx2 + 1);
        cont_set(st, cfb2, 6, cont_get(st, fb, 6));
        cont_set(st, cfb2, 7, nh2);
        cont_set(st, fb, 1, 3);
        return 2;
    };
    // stage 0 enter
    let defrec: u64 = 0; LOAD64_AT(defrec, OFFSET_PTR(OFFSET_PTR(st, 1207963648), (ast * 4 + 1) * 8));
    let dbuf: ptr = defs_buf(st);
    let pcount: u64 = ld64(dbuf, defrec * 8 + 5);
    cont_set(st, fb, 19, defrec);
    cont_set(st, fb, 18, pcount);
    let idx: u64 = cont_get(st, fb, 5);
    if idx >= pcount {
        st_set(st, 59, cont_get(st, fb, 7));
        cont_set(st, fb, 1, 4);
        susp_perm(st);
        let rb: i32 = eval(st, ld64(dbuf, defrec * 8 + 3), val, outsel);
        if rb == 2 { return 2; };
        return params_finish(st, fb, rb);
    };
    let pstart: u64 = ld64(dbuf, defrec * 8 + 4);
    let pdollar: u64 = ld64(astpairs_buf(st), (pstart + idx) * 4 + 2);
    let pslot: u64 = ld64(astpairs_buf(st), (pstart + idx) * 4 + 3);
    let arg: u64 = ld64(astpairs_buf(st), (ast_get(st, ast, 2) + idx) * 4 + 3);
    if pdollar == 0 {
        let save_cnt0: u64 = st_get(st, 60);
        let nh: u64 = env_push(st, pslot, arg, cont_get(st, fb, 6) + 1, cont_get(st, fb, 7));
        if st_get(st, 34) != 0 { st_set(st, 60, save_cnt0); return params_finish(st, fb, 0); };
        cont_set(st, fb, 16, save_cnt0);
        let cfb: u64 = cont_push(st, 1);
        if cfb == 4294967295 { st_set(st, 60, save_cnt0); return params_finish(st, fb, 0); };
        cont_set(st, cfb, 2, ast);
        cont_set(st, cfb, 3, val);
        cont_set(st, cfb, 4, outsel);
        cont_set(st, cfb, 5, idx + 1);
        cont_set(st, cfb, 6, cont_get(st, fb, 6));
        cont_set(st, cfb, 7, nh);
        cont_set(st, fb, 1, 3);
        return 2;
    };
    st_set(st, 59, cont_get(st, fb, 6));
    cont_set(st, fb, 13, list_len(st, 2));
    cont_set(st, fb, 1, 1);
    susp_perm(st);
    let ra: i32 = eval(st, arg, val, 2);
    if ra == 2 { return 2; };
    return drive_params(st, fb);
}

fn push_def_frame(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let fb: u64 = cont_push(st, 1);
    if fb == 4294967295 { return 0; };
    cont_set(st, fb, 2, ast);
    cont_set(st, fb, 3, val);
    cont_set(st, fb, 4, outsel);
    cont_set(st, fb, 5, 0);
    cont_set(st, fb, 6, st_get(st, 59));
    cont_set(st, fb, 7, ld64(defs_buf(st), ast_get(st, ast, 1) * 8 + 6));
    cont_set(st, fb, 8, 1);
    cont_set(st, fb, 9, st_get(st, 59));
    cont_set(st, fb, 10, st_get(st, 60));
    cont_set(st, fb, 11, st_get(st, 63));
    cont_set(st, fb, 12, st_get(st, 64));
    return 1;
}

fn def_drive(st: ptr, base: u64) -> i32 {
    st_set(st, 140, st_get(st, 140) + 1);
    let save_perm: u64 = st_get(st, 132);
    st_set(st, 132, 1);
    while st_get(st, 138) < base || st_get(st, 137) != 0 {
        if st_get(st, 137) != 0 {
            st_set(st, 137, 0);
            if push_def_frame(st, st_get(st, 134), st_get(st, 135), st_get(st, 136)) == 0 {
                st_set(st, 65, st_get(st, 65) - 1);
                st_set(st, 133, 0);
                continue;
            };
            continue;
        };
        let fb: u64 = st_get(st, 138);
        let tag: u64 = scratch_get(st, fb);
        let r: i32 = 0;
        if tag == 1 { r = drive_params(st, fb); };
        if tag == 2 { r = drive_pipe_cont(st, fb); };
        if tag == 3 { r = drive_cpipe_cont(st, fb); };
        if tag == 4 { r = drive_if(st, fb); };
        if tag == 5 { r = drive_try(st, fb); };
        if tag == 6 { r = drive_bind(st, fb); };
        if tag == 7 { r = drive_comma(st, fb); };
        if tag == 8 { r = drive_alt(st, fb); };
        if tag == 9 { r = drive_opt(st, fb); };
        if tag == 10 { r = drive_closure(st, fb); };
        if r == 2 { continue; };
        st_set(st, 138, fb + 32);
        st_set(st, 133, r as u64);
    }
    st_set(st, 132, save_perm);
    st_set(st, 140, st_get(st, 140) - 1);
    return st_get(st, 133) as i32;
}

fn eval_defcall(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    if st_get(st, 65) >= 4096 { return runtime_err_msg(st, 64, 0, 0); };
    st_set(st, 65, st_get(st, 65) + 1);
    if st_get(st, 132) != 0 {
        st_set(st, 134, ast);
        st_set(st, 135, val);
        st_set(st, 136, outsel);
        st_set(st, 137, 1);
        return 2;
    };
    let base: u64 = st_get(st, 138);
    if push_def_frame(st, ast, val, outsel) == 0 {
        st_set(st, 65, st_get(st, 65) - 1);
        return 0;
    };
    return def_drive(st, base);
}

// If frame fields: 5 mark, 6 end, 7 i. Stages: 0 cond, 1 capture,
// 2 branch loop, 3 branch-awaiting.
fn drive_if(st: ptr, fb: u64) -> i32 {
    let ast: u64 = cont_get(st, fb, 2);
    let val: u64 = cont_get(st, fb, 3);
    let outsel: u64 = cont_get(st, fb, 4);
    let stage: u64 = cont_get(st, fb, 1);
    if stage == 3 {
        let bres: i32 = st_get(st, 133) as i32;
        if bres == 0 {
            list2_compact(st, cont_get(st, fb, 5), cont_get(st, fb, 6));
            return 0;
        };
        cont_set(st, fb, 7, cont_get(st, fb, 7) + 1);
        cont_set(st, fb, 1, 2);
        stage = 2;
    };
    if stage == 0 {
        cont_set(st, fb, 5, list_len(st, 2));
        cont_set(st, fb, 1, 1);
        susp_perm(st);
        let rc0: i32 = eval(st, ast_get(st, ast, 1), val, 2);
        if rc0 == 2 { return 2; };
        stage = 1;
    };
    if stage == 1 {
        let mark: u64 = cont_get(st, fb, 5);
        let end: u64 = list_len(st, 2);
        cont_set(st, fb, 6, end);
        let err: u64 = st_get(st, 34);
        st_set(st, 34, 0);
        if err != 0 {
            discard_set(st, outsel, list_len(st, outsel));
            err_collect(st);
            list2_compact(st, mark, end);
            st_set(st, 34, err);
            return 0;
        };
        cont_set(st, fb, 7, mark);
        cont_set(st, fb, 1, 2);
        stage = 2;
    };
    let mark2: u64 = cont_get(st, fb, 5);
    let end2: u64 = cont_get(st, fb, 6);
    let i2: u64 = cont_get(st, fb, 7);
    while i2 < end2 {
        let cv: u64 = list_get(st, 2, i2);
        cont_set(st, fb, 7, i2);
        cont_set(st, fb, 1, 3);
        let bast: u64 = ast_get(st, ast, 3);
        if truthy(st, cv) != 0 { bast = ast_get(st, ast, 2); };
        susp_perm(st);
        let rb2: i32 = eval(st, bast, val, outsel);
        if rb2 == 2 { return 2; };
        if rb2 == 0 {
            list2_compact(st, mark2, end2);
            return 0;
        };
        i2 = i2 + 1;
    }
    list2_compact(st, mark2, end2);
    return 1;
}

fn eval_if32(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let fb: u64 = cont_push(st, 4);
    if fb == 4294967295 { return 0; };
    cont_set(st, fb, 2, ast);
    cont_set(st, fb, 3, val);
    cont_set(st, fb, 4, outsel);
    let r: i32 = drive_if(st, fb);
    if r == 2 { return 2; };
    cont_pop(st, fb);
    return r;
}

// Try frame stages: 0 body, 1 body-done, 2 catch-awaiting.
fn drive_try(st: ptr, fb: u64) -> i32 {
    let ast: u64 = cont_get(st, fb, 2);
    let val: u64 = cont_get(st, fb, 3);
    let outsel: u64 = cont_get(st, fb, 4);
    let stage: u64 = cont_get(st, fb, 1);
    if stage == 2 { return st_get(st, 133) as i32; };
    if stage == 0 {
        cont_set(st, fb, 1, 1);
        susp_perm(st);
        let rb: i32 = eval(st, ast_get(st, ast, 1), val, outsel);
        if rb == 2 { return 2; };
        stage = 1;
    };
    if st_get(st, 34) == 0 { return 1; };
    let ev: u64 = st_get(st, 56);
    if ev == 0 {
        let gs: u64 = st_get(st, 14);
        if gs + 128 <= 536870912 {
            let gn: i32 = fmt_err_msg(OFFSET_PTR(strs_buf(st), gs), 14, 0, 0);
            st_set(st, 14, gs + (gn as u64));
            ev = node_new(st, 4, gs, gn as u64, 0) + 1;
        };
        if ev == 0 { ev = st_get(st, 35) + 1; };
    };
    if st_get(st, 53) == 2 && st_get(st, 57) == outsel + 1 && st_get(st, 58) <= list_len(st, outsel) {
        list_set_len(st, outsel, st_get(st, 58));
    };
    if st_get(st, 53) == 1 && outsel != 1 {
        let pi: u64 = st_get(st, 54);
        let pe: u64 = st_get(st, 55);
        while pi < pe {
            list_push(st, outsel, list_get(st, 1, pi));
            pi = pi + 1;
        }
        list_set_len(st, 1, st_get(st, 54));
    };
    st_set(st, 34, 0);
    st_set(st, 53, 0);
    st_set(st, 54, list_len(st, 1));
    st_set(st, 55, list_len(st, 1));
    st_set(st, 56, 0);
    st_set(st, 57, 0);
    st_set(st, 58, 0);
    let h: u64 = 0; LOAD64_AT(h, OFFSET_PTR(OFFSET_PTR(st, 1207963648), (ast * 4 + 2) * 8));
    if h == 0 { return 1; };
    cont_set(st, fb, 1, 2);
    susp_perm(st);
    let rc2: i32 = eval(st, h - 1, ev - 1, outsel);
    if rc2 == 2 { return 2; };
    return rc2;
}

fn eval_try33(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let fb: u64 = cont_push(st, 5);
    if fb == 4294967295 { return 0; };
    cont_set(st, fb, 2, ast);
    cont_set(st, fb, 3, val);
    cont_set(st, fb, 4, outsel);
    let r: i32 = drive_try(st, fb);
    if r == 2 { return 2; };
    cont_pop(st, fb);
    return r;
}

// Bind frame fields: 5 mark, 6 end, 7 lerr, 8 lpstart, 9 omark,
// 10 i, 11 save_head, 12 save_cnt, 13 rerr. Stages: 0 source,
// 1 capture, 2 loop, 3 body-awaiting.
fn bind_finish(st: ptr, fb: u64) -> i32 {
    let outsel: u64 = cont_get(st, fb, 4);
    let mark: u64 = cont_get(st, fb, 5);
    let end: u64 = cont_get(st, fb, 6);
    let lerr: u64 = cont_get(st, fb, 7);
    let rerr: u64 = cont_get(st, fb, 13);
    if lerr != 0 {
        let dstart: u64 = cont_get(st, fb, 9);
        if outsel == 2 { dstart = mark; };
        discard_set(st, outsel, dstart);
    };
    list2_compact(st, mark, end);
    if lerr != 0 {
        list_set_len(st, 1, cont_get(st, fb, 8));
        st_set(st, 54, cont_get(st, fb, 8));
        st_set(st, 55, cont_get(st, fb, 8));
        st_set(st, 53, 2);
        st_set(st, 34, lerr);
        return 0;
    };
    if rerr != 0 {
        st_set(st, 34, rerr);
        return 0;
    };
    return 1;
}

fn drive_bind(st: ptr, fb: u64) -> i32 {
    let ast: u64 = cont_get(st, fb, 2);
    let val: u64 = cont_get(st, fb, 3);
    let outsel: u64 = cont_get(st, fb, 4);
    let stage: u64 = cont_get(st, fb, 1);
    if stage == 3 {
        st_set(st, 59, cont_get(st, fb, 11));
        st_set(st, 60, cont_get(st, fb, 12));
        if st_get(st, 34) != 0 {
            cont_set(st, fb, 13, st_get(st, 34));
            return bind_finish(st, fb);
        };
        cont_set(st, fb, 10, cont_get(st, fb, 10) + 1);
        cont_set(st, fb, 1, 2);
        stage = 2;
    };
    if stage == 0 {
        cont_set(st, fb, 5, list_len(st, 2));
        cont_set(st, fb, 1, 1);
        susp_perm(st);
        let rs: i32 = eval(st, ast_get(st, ast, 1), val, 2);
        if rs == 2 { return 2; };
        stage = 1;
    };
    if stage == 1 {
        cont_set(st, fb, 6, list_len(st, 2));
        cont_set(st, fb, 7, st_get(st, 34));
        cont_set(st, fb, 8, st_get(st, 54));
        st_set(st, 34, 0);
        st_set(st, 53, 0);
        cont_set(st, fb, 9, list_len(st, outsel));
        cont_set(st, fb, 10, cont_get(st, fb, 5));
        cont_set(st, fb, 13, 0);
        cont_set(st, fb, 1, 2);
        stage = 2;
    };
    let i: u64 = cont_get(st, fb, 10);
    let end: u64 = cont_get(st, fb, 6);
    while i < end {
        let save_head: u64 = st_get(st, 59);
        let save_cnt: u64 = st_get(st, 60);
        if bind_pattern(st, ast_get(st, ast, 2), list_get(st, 2, i)) == 0 {
            cont_set(st, fb, 13, st_get(st, 34));
            st_set(st, 59, save_head);
            st_set(st, 60, save_cnt);
            return bind_finish(st, fb);
        };
        cont_set(st, fb, 10, i);
        cont_set(st, fb, 11, save_head);
        cont_set(st, fb, 12, save_cnt);
        cont_set(st, fb, 1, 3);
        susp_perm(st);
        let rb: i32 = eval(st, ast_get(st, ast, 3), val, outsel);
        if rb == 2 { return 2; };
        st_set(st, 59, save_head);
        st_set(st, 60, save_cnt);
        if st_get(st, 34) != 0 {
            cont_set(st, fb, 13, st_get(st, 34));
            return bind_finish(st, fb);
        };
        i = i + 1;
    }
    return bind_finish(st, fb);
}

fn eval_bind39(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let fb: u64 = cont_push(st, 6);
    if fb == 4294967295 { return 0; };
    cont_set(st, fb, 2, ast);
    cont_set(st, fb, 3, val);
    cont_set(st, fb, 4, outsel);
    let r: i32 = drive_bind(st, fb);
    if r == 2 { return 2; };
    cont_pop(st, fb);
    return r;
}

// Comma stages: 0 lhs, 1 lhs-done, 2 rhs-awaiting.
fn drive_comma(st: ptr, fb: u64) -> i32 {
    let ast: u64 = cont_get(st, fb, 2);
    let val: u64 = cont_get(st, fb, 3);
    let outsel: u64 = cont_get(st, fb, 4);
    let stage: u64 = cont_get(st, fb, 1);
    if stage == 2 { return st_get(st, 133) as i32; };
    if stage == 0 {
        cont_set(st, fb, 1, 1);
        susp_perm(st);
        let rl: i32 = eval(st, ast_get(st, ast, 1), val, outsel);
        if rl == 2 { return 2; };
        stage = 1;
    };
    if st_get(st, 34) != 0 { return 0; };
    cont_set(st, fb, 1, 2);
    susp_perm(st);
    let rr: i32 = eval(st, ast_get(st, ast, 2), val, outsel);
    if rr == 2 { return 2; };
    return rr;
}

fn eval_comma6(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let fb: u64 = cont_push(st, 7);
    if fb == 4294967295 { return 0; };
    cont_set(st, fb, 2, ast);
    cont_set(st, fb, 3, val);
    cont_set(st, fb, 4, outsel);
    let r: i32 = drive_comma(st, fb);
    if r == 2 { return 2; };
    cont_pop(st, fb);
    return r;
}

// Alt fields: 5 mark, 6 end, 7 err, 8 lpstart, 9 omark.
// Stages: 0 lhs, 1 capture, 2 rhs-awaiting.
fn drive_alt(st: ptr, fb: u64) -> i32 {
    let ast: u64 = cont_get(st, fb, 2);
    let val: u64 = cont_get(st, fb, 3);
    let outsel: u64 = cont_get(st, fb, 4);
    let stage: u64 = cont_get(st, fb, 1);
    if stage == 2 { return st_get(st, 133) as i32; };
    if stage == 0 {
        cont_set(st, fb, 5, list_len(st, 2));
        cont_set(st, fb, 1, 1);
        susp_perm(st);
        let rl: i32 = eval(st, ast_get(st, ast, 1), val, 2);
        if rl == 2 { return 2; };
        stage = 1;
    };
    let mark: u64 = cont_get(st, fb, 5);
    let end: u64 = list_len(st, 2);
    let err: u64 = st_get(st, 34);
    let lpstart: u64 = st_get(st, 54);
    st_set(st, 34, 0);
    st_set(st, 53, 0);
    let kept: u64 = 0;
    let omark: u64 = list_len(st, outsel);
    let i: u64 = mark;
    while i < end {
        let v: u64 = list_get(st, 2, i);
        if truthy(st, v) != 0 {
            list_push(st, outsel, v);
            kept = kept + 1;
        };
        i = i + 1;
    }
    let perr: u64 = st_get(st, 34);
    if err != 0 {
        let dstart: u64 = omark;
        if outsel == 2 { dstart = mark; };
        discard_set(st, outsel, dstart);
    };
    list2_compact(st, mark, end);
    if perr != 0 { return 0; };
    if err != 0 {
        list_set_len(st, 1, lpstart);
        st_set(st, 54, lpstart);
        st_set(st, 55, lpstart);
        st_set(st, 53, 2);
        st_set(st, 34, err);
        return 0;
    };
    if kept == 0 {
        cont_set(st, fb, 1, 2);
        susp_perm(st);
        let rr: i32 = eval(st, ast_get(st, ast, 2), val, outsel);
        if rr == 2 { return 2; };
        return rr;
    };
    return 1;
}

fn eval_alt25(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let fb: u64 = cont_push(st, 8);
    if fb == 4294967295 { return 0; };
    cont_set(st, fb, 2, ast);
    cont_set(st, fb, 3, val);
    cont_set(st, fb, 4, outsel);
    let r: i32 = drive_alt(st, fb);
    if r == 2 { return 2; };
    cont_pop(st, fb);
    return r;
}

// Opt stages: 0 body, 1 body-done.
fn drive_opt(st: ptr, fb: u64) -> i32 {
    let ast: u64 = cont_get(st, fb, 2);
    let val: u64 = cont_get(st, fb, 3);
    let outsel: u64 = cont_get(st, fb, 4);
    let stage: u64 = cont_get(st, fb, 1);
    if stage == 0 {
        cont_set(st, fb, 1, 1);
        susp_perm(st);
        let rb: i32 = eval(st, ast_get(st, ast, 1), val, outsel);
        if rb == 2 { return 2; };
        stage = 1;
    };
    if st_get(st, 34) == 0 { return 1; };
    if st_get(st, 53) == 2 && st_get(st, 57) == outsel + 1 && st_get(st, 58) <= list_len(st, outsel) {
        list_set_len(st, outsel, st_get(st, 58));
    };
    if st_get(st, 53) == 1 && outsel != 1 {
        let pi: u64 = st_get(st, 54);
        let pend: u64 = st_get(st, 55);
        while pi < pend {
            list_push(st, outsel, list_get(st, 1, pi));
            pi = pi + 1;
        }
        list_set_len(st, 1, st_get(st, 54));
    };
    st_set(st, 34, 0);
    st_set(st, 53, 0);
    st_set(st, 54, list_len(st, 1));
    st_set(st, 55, list_len(st, 1));
    st_set(st, 56, 0);
    st_set(st, 57, 0);
    st_set(st, 58, 0);
    return 1;
}

fn eval_opt29(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let fb: u64 = cont_push(st, 9);
    if fb == 4294967295 { return 0; };
    cont_set(st, fb, 2, ast);
    cont_set(st, fb, 3, val);
    cont_set(st, fb, 4, outsel);
    let r: i32 = drive_opt(st, fb);
    if r == 2 { return 2; };
    cont_pop(st, fb);
    return r;
}

// Closure frame fields: 5 save_head. GT billing: a closure
// invocation is one live frame (cap 4096 with defcalls).
fn drive_closure(st: ptr, fb: u64) -> i32 {
    st_set(st, 59, cont_get(st, fb, 5));
    st_set(st, 65, st_get(st, 65) - 1);
    return st_get(st, 133) as i32;
}

fn eval_closure48(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let node2: u64 = env_lookup(st, ast_get(st, ast, 1));
    if node2 == 0 { return runtime_err(st); };
    let chead1: u64 = ld64(env_buf(st), (node2 - 1) * 4 + 2);
    if chead1 == 0 { return runtime_err(st); };
    let cast: u64 = ld64(env_buf(st), (node2 - 1) * 4 + 1);
    if st_get(st, 65) >= 4096 { return runtime_err_msg(st, 64, 0, 0); };
    st_set(st, 65, st_get(st, 65) + 1);
    let save_head: u64 = st_get(st, 59);
    let fb: u64 = cont_push(st, 10);
    if fb == 4294967295 {
        st_set(st, 65, st_get(st, 65) - 1);
        return 0;
    };
    cont_set(st, fb, 5, save_head);
    st_set(st, 59, chead1 - 1);
    susp_perm(st);
    let r: i32 = eval(st, cast, val, outsel);
    if r == 2 { return 2; };
    cont_pop(st, fb);
    st_set(st, 59, save_head);
    st_set(st, 65, st_get(st, 65) - 1);
    return r;
}


'''
src = src[:ps] + params_new + src[pe:]

# ---------- 3. pipe machines: suspension-aware loops ----------
# bounds: pipe frames must stay below the cont stack pointer
src = src.replace("if top + 20 > 8388608 { return runtime_err_msg(st, 64, 0, 0); };",
                  "if top + 20 > st_get(st, 138) { return runtime_err_msg(st, 64, 0, 0); };")
src = src.replace("if top + 12 > 8388608 { return runtime_err_msg(st, 64, 0, 0); };",
                  "if top + 12 > st_get(st, 138) { return runtime_err_msg(st, 64, 0, 0); };")

cs = src.index("fn eval_pipe_chunked(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {")
ce = src.index("fn eval_reduce_chunked(st: ptr")
cold = src[cs:ce]
assert "budget_restore" in cold and "list3_compact" in cold

chunked_new = r'''fn drive_cpipe_cont(st: ptr, fb: u64) -> i32 {
    let base: u64 = cont_get(st, fb, 5);
    if st_get(st, 17) <= base { return st_get(st, 133) as i32; };
    return cpipe_loop(st, base);
}

// Chunked pipe loop (muse 56118 explicit-stack + def trampoline
// suspension): LHS spine frames on scratch. Stage 0 enters LHS,
// stage 1 captures LHS results and budget state, stage 3 maps RHS
// per chunk item (suspendable; i/rerr in frame fields 16/17) and
// finishes. Frame layout as before plus stage 3.
fn cpipe_loop(st: ptr, base: u64) -> i32 {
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
                let cfb: u64 = cont_push(st, 3);
                if cfb == 4294967295 { return 0; };
                cont_set(st, cfb, 5, base);
                susp_perm(st);
                let rl: i32 = eval(st, lhs, fval, 3);
                if rl == 2 { return 2; };
                cont_pop(st, cfb);
            };
            continue;
        };
        if stage == 1 {
            let mark1: u64 = scratch_get(st, fb + 12);
            let lerr: u64 = st_get(st, 34);
            st_set(st, 34, 0);
            st_set(st, 53, 0);
            if lerr != 0 && st_get(st, 57) == 4 && st_get(st, 58) <= list_len(st, 3) && st_get(st, 58) >= mark1 {
                list_set_len(st, 3, st_get(st, 58));
            };
            let items: u64 = list_len(st, 3) - mark1;
            sd64(scratch_buf(st), fb + 14, items);
            sd64(scratch_buf(st), fb + 15, lerr);
            sd64(scratch_buf(st), fb + 16, 0);
            sd64(scratch_buf(st), fb + 17, 0);
            sd64(scratch_buf(st), fb, 3);
            stage = 3;
        };
        // stage 3: map RHS over chunk items, then finish frame
        let mark3: u64 = scratch_get(st, fb + 12);
        let remaining3: u64 = scratch_get(st, fb + 13);
        let s_active3: u64 = scratch_get(st, fb + 8);
        let s_mark3: u64 = scratch_get(st, fb + 9);
        let s_n3: u64 = scratch_get(st, fb + 10);
        let s_skip3: u64 = scratch_get(st, fb + 11);
        let lpstart3: u64 = scratch_get(st, fb + 5);
        let lerr3: u64 = scratch_get(st, fb + 15);
        let items3: u64 = scratch_get(st, fb + 14);
        st_set(st, 67, s_active3);
        st_set(st, 68, mark3 + items3);
        st_set(st, 69, s_n3 - (mark3 - s_mark3));
        st_set(st, 70, 0);
        st_set(st, 72, 0);
        let rerr: u64 = scratch_get(st, fb + 17);
        let i: u64 = scratch_get(st, fb + 16);
        if stage == 4 {
            // RHS eval for item i completed through a suspension:
            // last_result/slot34 are its outcome; do not re-eval.
            if st_get(st, 34) != 0 { rerr = st_get(st, 34); };
            if st_get(st, 34) == 0 { i = i + 1; };
            sd64(scratch_buf(st), fb, 3);
        };
        while i < items3 && rerr == 0 {
            let cfb3: u64 = cont_push(st, 3);
            if cfb3 == 4294967295 { return 0; };
            cont_set(st, cfb3, 5, base);
            susp_perm(st);
            let rr: i32 = eval(st, ast_get(st, fast, 2), list_get(st, 3, mark3 + i), fout);
            if rr == 2 {
                sd64(scratch_buf(st), fb + 16, i);
                sd64(scratch_buf(st), fb, 4);
                return 2;
            };
            cont_pop(st, cfb3);
            if st_get(st, 34) != 0 { rerr = st_get(st, 34); continue; };
            i = i + 1;
        }
        list3_compact(st, mark3, mark3 + items3);
        budget_restore(st, s_active3, s_mark3, s_n3, s_skip3);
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
        if lerr3 != 0 {
            list_set_len(st, 1, lpstart3);
            st_set(st, 54, lpstart3);
            st_set(st, 55, lpstart3);
            st_set(st, 53, 0);
            st_set(st, 34, lerr3);
            st_set(st, 17, fb);
            result = 0;
            continue;
        };
        if items3 < remaining3 {
            st_set(st, 17, fb);
            result = 1;
            continue;
        };
        sd64(scratch_buf(st), fb + 6, scratch_get(st, fb + 6) + items3);
        let nchunk: u64 = scratch_get(st, fb + 7) * 2;
        if nchunk > 1048576 { nchunk = 1048576; };
        sd64(scratch_buf(st), fb + 7, nchunk);
        sd64(scratch_buf(st), fb, 0);
    }
    st_set(st, 17, base);
    return result;
}

fn eval_pipe_chunked(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    let base: u64 = st_get(st, 17);
    if cpipe_push(st, ast, val, outsel) == 0 { st_set(st, 17, base); return 0; };
    return cpipe_loop(st, base);
}


'''
src = src[:cs] + chunked_new + src[ce:]

ps2 = src.index("fn eval_pipe5(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {")
pe2 = src.index("fn eval_weight(st: ptr")
pold2 = src[ps2:pe2]
assert "eval_pipe_chunked" in pold2 and "discard_set" in pold2

plain_new = r'''fn drive_pipe_cont(st: ptr, fb: u64) -> i32 {
    let base: u64 = cont_get(st, fb, 5);
    if st_get(st, 17) <= base { return st_get(st, 133) as i32; };
    return pipe_loop(st, base);
}

// Pipe loop (muse 56118 explicit-stack + def trampoline
// suspension): LHS spine frames on scratch; stage 2 maps RHS per
// item (suspendable; i in frame field 9). Error precedence as the
// recursive version (lerr discards RHS outputs and wins over rerr).
fn pipe_loop(st: ptr, base: u64) -> i32 {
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
                let cfb: u64 = cont_push(st, 2);
                if cfb == 4294967295 { return 0; };
                cont_set(st, cfb, 5, base);
                susp_perm(st);
                let rl: i32 = eval(st, lhs, fval, 2);
                if rl == 2 { return 2; };
                cont_pop(st, cfb);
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
        let rerr: u64 = scratch_get(st, fb + 10);
        let i: u64 = scratch_get(st, fb + 9);
        if stage == 3 {
            // RHS eval for item i completed through a suspension:
            // last_result/slot34 are its outcome; do not re-eval.
            if st_get(st, 34) != 0 { rerr = st_get(st, 34); };
            if st_get(st, 34) == 0 { i = i + 1; };
            sd64(scratch_buf(st), fb, 2);
        };
        while i < end && rerr == 0 {
            let cfb2: u64 = cont_push(st, 2);
            if cfb2 == 4294967295 { return 0; };
            cont_set(st, cfb2, 5, base);
            susp_perm(st);
            let rr: i32 = eval(st, ast_get(st, fast, 2), list_get(st, 2, i), fout);
            if rr == 2 {
                sd64(scratch_buf(st), fb + 9, i);
                sd64(scratch_buf(st), fb, 3);
                return 2;
            };
            cont_pop(st, cfb2);
            if st_get(st, 34) != 0 { rerr = st_get(st, 34); continue; };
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

fn eval_pipe5(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    if st_get(st, 67) != 0 { return eval_pipe_chunked(st, ast, val, outsel); };
    let base: u64 = st_get(st, 17);
    if pipe_push(st, ast, val, outsel) == 0 { st_set(st, 17, base); return 0; };
    return pipe_loop(st, base);
}

'''
src = src[:ps2] + plain_new + src[pe2:]

# ---------- 4. eval_rec dispatch swaps ----------
swaps = [
    ("    if kind == 6 {\n        eval(st, ast_get(st, ast, 1), val, outsel);\n        if st_get(st, 34) != 0 { return 0; };\n        return eval(st, ast_get(st, ast, 2), val, outsel);\n    };",
     "    if kind == 6 { return eval_comma6(st, ast, val, outsel); };"),
    ("    if kind == 41 {\n        sd64(defs_buf(st), ast_get(st, ast, 1) * 8 + 6, st_get(st, 59));\n        return eval(st, ast_get(st, ast, 2), val, outsel);\n    };",
     "    if kind == 41 {\n        sd64(defs_buf(st), ast_get(st, ast, 1) * 8 + 6, st_get(st, 59));\n        st_set(st, 131, st_get(st, 132));\n        return eval(st, ast_get(st, ast, 2), val, outsel);\n    };"),
]
for old, new in swaps:
    assert old in src, old[:60]
    src = src.replace(old, new)

# kind 48 closure -> framed (anchors scoped to eval_rec)
er = src.index("fn eval_rec(st: ptr")
k48s = src.index("    if kind == 48 {", er)
k48e = src.index("    if kind == 41 {", er)
k48old = src[k48s:k48e]
assert "chead1" in k48old
src = src[:k48s] + "    if kind == 48 { return eval_closure48(st, ast, val, outsel); };\n" + src[k48e:]

# kind 39 bind -> framed
er = src.index("fn eval_rec(st: ptr")
k39s = src.index("    if kind == 39 {", er)
k39e = src.index("    if kind == 19 {", er)
k39old = src[k39s:k39e]
assert "bind_pattern" in k39old
src = src[:k39s] + "    if kind == 39 { return eval_bind39(st, ast, val, outsel); };\n" + src[k39e:]

# kind 32 if -> framed
er = src.index("fn eval_rec(st: ptr")
k32s = src.index("    if kind == 32 {", er)
k32e = src.index("    if kind == 33 {", er)
k32old = src[k32s:k32e]
assert "truthy" in k32old
src = src[:k32s] + "    if kind == 32 { return eval_if32(st, ast, val, outsel); };\n" + src[k32e:]

# kind 33 try -> framed
er = src.index("fn eval_rec(st: ptr")
k33s = src.index("    if kind == 33 {", er)
k33e = src.index("    if kind == 1 { return eval_seg", er)
k33old = src[k33s:k33e]
assert "fmt_err_msg" in k33old
src = src[:k33s] + "    if kind == 33 { return eval_try33(st, ast, val, outsel); };\n" + src[k33e:]

# kind 25 alt -> framed
er = src.index("fn eval_rec(st: ptr")
k25s = src.index("    if kind == 25 {", er)
k25e = src.index("    if kind == 26 {", er)
k25old = src[k25s:k25e]
assert "kept" in k25old
src = src[:k25s] + "    if kind == 25 { return eval_alt25(st, ast, val, outsel); };\n" + src[k25e:]

# kind 29 opt -> framed
er = src.index("fn eval_rec(st: ptr")
k29s = src.index("    if kind == 29 {", er)
k29e = src.index("    if kind == 10 {", er)
k29old = src[k29s:k29e]
assert "st_set(st, 58, 0)" in k29old
src = src[:k29s] + "    if kind == 29 { return eval_opt29(st, ast, val, outsel); };\n" + src[k29e:]

# ---------- 5. reset slots ----------
old_reset = """    st_set(st, 59, 0);
    st_set(st, 60, 0);
    st_set(st, 65, 0);"""
new_reset = """    st_set(st, 59, 0);
    st_set(st, 60, 0);
    st_set(st, 65, 0);
    st_set(st, 131, 0);
    st_set(st, 132, 0);
    st_set(st, 133, 0);
    st_set(st, 137, 0);
    st_set(st, 138, 8388608);
    st_set(st, 140, 0);"""
assert old_reset in src
src = src.replace(old_reset, new_reset, 1)

open(P, "w").write(src)
print("patched sajq.sla md5", hashlib.md5(src.encode()).hexdigest())
