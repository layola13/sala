#!/usr/bin/env python3
# Replace recursive mod_rec with explicit-stack version (muse 55930).
import sys
path = "demos/bjq/sajq.sla"
s = open(path).read()
start = s.index("fn mod_rec(")
end = s.index("\nfn assign_fail(")
old = s[start:end]
assert "mod_rec(st, child" in old and "st_get(st, 113)" in old, "unexpected old mod_rec"
new = '''// Explicit-stack mod_rec (muse 55930): the former native recursion
// (depth guard slot113: llvm 4000 / asm 4000 in practice) becomes a
// frame stack on scratch. Frame header 16 entries: cur, orig, depth,
// icount, next instr i, imark, prev frame base (8388608 = none),
// phase (0 build instrs + array sort, 1 run instrs, 2 consume child
// result), child result sub, slot74 captured at child pop, pending
// ck/ca/cb, slot74 saved before child (sw0), record chain head,
// frame val. Instrs follow the header at imark, 6 entries each,
// built and sorted exactly as the recursive version built them.
// The top frame base lives in a local, not a state slot, because
// mod_leaf mode 1 re-enters mod_rec through eval -> eval_assignlike;
// slot17 is kept at the stack top end whenever mod_leaf/mod_child
// run, so the nested assignlike scratch reservation (+300000) and
// nested frames land above every live frame. Depth is bounded by
// slot126 and by scratch capacity (frame alloc and instr pushes
// fail through err64 / slot34, never silently). Error exits unwind
// slot74 through the awaiting parents exactly as the recursive
// returns did.
fn mod_unwind74(st: ptr, fb: u64) -> i32 {
    let tmp: u64 = fb;
    while tmp != 8388608 {
        let prev: u64 = scratch_get(st, tmp + 6);
        if prev != 8388608 { st_set(st, 74, scratch_get(st, prev + 13)); };
        tmp = prev;
    }
    return 0;
}

fn mod_rec(st: ptr, val: u64, orig: u64, rmark: u64, head: u64, depth: u64, mode: u64, arg: u64, op: u64) -> u64 {
    if depth >= st_get(st, 126) { runtime_err_msg(st, 64, 0, 0); return 4294967297; };
    let rootbase: u64 = st_get(st, 17);
    if rootbase + 16 > 8388608 { runtime_err_msg(st, 64, 0, 0); return 4294967297; };
    let fb: u64 = rootbase;
    sd64(scratch_buf(st), fb, val);
    sd64(scratch_buf(st), fb + 1, orig);
    sd64(scratch_buf(st), fb + 2, depth);
    sd64(scratch_buf(st), fb + 3, 0);
    sd64(scratch_buf(st), fb + 4, 0);
    sd64(scratch_buf(st), fb + 5, fb + 16);
    sd64(scratch_buf(st), fb + 6, 8388608);
    sd64(scratch_buf(st), fb + 7, 0);
    sd64(scratch_buf(st), fb + 8, 0);
    sd64(scratch_buf(st), fb + 9, 0);
    sd64(scratch_buf(st), fb + 10, 0);
    sd64(scratch_buf(st), fb + 11, 0);
    sd64(scratch_buf(st), fb + 12, 0);
    sd64(scratch_buf(st), fb + 13, 0);
    sd64(scratch_buf(st), fb + 14, head);
    sd64(scratch_buf(st), fb + 15, val);
    st_set(st, 17, fb + 16);
    while fb != 8388608 {
        let phase: u64 = scratch_get(st, fb + 7);
        if phase == 0 {
            let fdepth: u64 = scratch_get(st, fb + 2);
            let fval: u64 = scratch_get(st, fb + 15);
            let imark: u64 = fb + 16;
            let icount: u64 = 0;
            let m: u64 = scratch_get(st, fb + 14);
            let buildfail: u64 = 0;
            while m != 0 && buildfail == 0 {
                let rec: u64 = list_get(st, 1, m - 1);
                let nextm: u64 = list_get(st, 1, m);
                let cstart: u64 = list_get(st, 1, rmark + rec * 3);
                let clen: u64 = list_get(st, 1, rmark + rec * 3 + 1);
                if clen == fdepth {
                    scratch_push(st, 0);
                    scratch_push(st, 0);
                    scratch_push(st, 0);
                    scratch_push(st, 0);
                    scratch_push(st, 0);
                    scratch_push(st, 0);
                    icount = icount + 1;
                };
                if clen > fdepth {
                    let ck: u64 = list_get(st, 2, cstart + fdepth * 3);
                    let ca: u64 = list_get(st, 2, cstart + fdepth * 3 + 1);
                    let cb: u64 = list_get(st, 2, cstart + fdepth * 3 + 2);
                    let found: u64 = 0;
                    let j: u64 = 0;
                    while j < icount {
                        if scratch_get(st, imark + j * 6) == 1 && comp_eq(st, fval, scratch_get(st, imark + j * 6 + 1), scratch_get(st, imark + j * 6 + 2), scratch_get(st, imark + j * 6 + 3), ck, ca, cb) != 0 { found = j + 1; };
                        j = j + 1;
                    }
                    let entry: u64 = list_len(st, 1);
                    if list_push(st, 1, rec) == 0 || list_push(st, 1, 0) == 0 {
                        buildfail = 1;
                    };
                    if buildfail == 0 && found == 0 {
                        scratch_push(st, 1);
                        scratch_push(st, ck);
                        scratch_push(st, ca);
                        scratch_push(st, cb);
                        scratch_push(st, entry + 1);
                        scratch_push(st, entry + 1);
                        icount = icount + 1;
                    };
                    if buildfail == 0 && found != 0 {
                        let tail: u64 = scratch_get(st, imark + (found - 1) * 6 + 5);
                        sd64(list_buf(st, 1), tail, entry + 1);
                        sd64(scratch_buf(st), imark + (found - 1) * 6 + 5, entry + 1);
                    };
                };
                m = nextm;
            }
            if buildfail != 0 {
                mod_unwind74(st, fb);
                st_set(st, 17, rootbase);
                return 4294967297;
            };
            if st_get(st, 34) != 0 {
                mod_unwind74(st, fb);
                st_set(st, 17, rootbase);
                return 4294967297;
            };
            if node_get(st, fval, 0) == 5 {
                let a: u64 = 0;
                while a < icount {
                    if scratch_get(st, imark + a * 6) == 1 && scratch_get(st, imark + a * 6 + 1) == 1 {
                        let b: u64 = a + 1;
                        while b < icount && scratch_get(st, imark + b * 6) == 1 && scratch_get(st, imark + b * 6 + 1) == 1 {
                            let cur6: u64 = b;
                            let moving: i32 = 1;
                            while cur6 > a && moving != 0 {
                                let previdx: i64 = comp_resolved_idx(st, fval, scratch_get(st, imark + (cur6 - 1) * 6 + 2));
                                let curidx: i64 = comp_resolved_idx(st, fval, scratch_get(st, imark + cur6 * 6 + 2));
                                if previdx >= curidx { moving = 0; };
                                if previdx < curidx {
                                    let s: u64 = 0;
                                    while s < 6 {
                                        let tmp: u64 = scratch_get(st, imark + (cur6 - 1) * 6 + s);
                                        sd64(scratch_buf(st), imark + (cur6 - 1) * 6 + s, scratch_get(st, imark + cur6 * 6 + s));
                                        sd64(scratch_buf(st), imark + cur6 * 6 + s, tmp);
                                        s = s + 1;
                                    }
                                    cur6 = cur6 - 1;
                                };
                            }
                            b = b + 1;
                        }
                        a = b;
                    };
                    if scratch_get(st, imark + a * 6) != 1 || scratch_get(st, imark + a * 6 + 1) != 1 { a = a + 1; };
                }
            };
            sd64(scratch_buf(st), fb + 3, icount);
            sd64(scratch_buf(st), fb + 4, 0);
            sd64(scratch_buf(st), fb + 7, 1);
            continue;
        };
        if phase == 1 {
            let i: u64 = scratch_get(st, fb + 4);
            let icount: u64 = scratch_get(st, fb + 3);
            if i >= icount {
                let res: u64 = scratch_get(st, fb);
                let prev: u64 = scratch_get(st, fb + 6);
                let swcap: u64 = st_get(st, 74);
                st_set(st, 17, fb);
                fb = prev;
                if fb == 8388608 {
                    st_set(st, 17, rootbase);
                    return res;
                };
                sd64(scratch_buf(st), fb + 8, res);
                sd64(scratch_buf(st), fb + 9, swcap);
                sd64(scratch_buf(st), fb + 7, 2);
                continue;
            };
            let imark: u64 = fb + 16;
            let ikind: u64 = scratch_get(st, imark + i * 6);
            if ikind == 0 {
                let cur: u64 = scratch_get(st, fb);
                let forig: u64 = scratch_get(st, fb + 1);
                let nv: u64 = mod_leaf(st, cur, forig, mode, arg, op);
                if nv == 4294967297 {
                    mod_unwind74(st, fb);
                    st_set(st, 17, rootbase);
                    return 4294967297;
                };
                if nv == 4294967296 {
                    let prev: u64 = scratch_get(st, fb + 6);
                    let swcap: u64 = st_get(st, 74);
                    st_set(st, 17, fb);
                    fb = prev;
                    if fb == 8388608 {
                        st_set(st, 17, rootbase);
                        return 4294967296;
                    };
                    sd64(scratch_buf(st), fb + 8, 4294967296);
                    sd64(scratch_buf(st), fb + 9, swcap);
                    sd64(scratch_buf(st), fb + 7, 2);
                    continue;
                };
                sd64(scratch_buf(st), fb, nv);
                sd64(scratch_buf(st), fb + 4, i + 1);
                continue;
            };
            let ck: u64 = scratch_get(st, imark + i * 6 + 1);
            let ca: u64 = scratch_get(st, imark + i * 6 + 2);
            let cb: u64 = scratch_get(st, imark + i * 6 + 3);
            let ghead: u64 = scratch_get(st, imark + i * 6 + 4);
            let cur: u64 = scratch_get(st, fb);
            let child: u64 = mod_child(st, cur, ck, ca, cb, mode);
            if child == 4294967297 {
                if mode == 2 && st_get(st, 34) == 0 {
                    st_set(st, 74, 1);
                    sd64(scratch_buf(st), fb + 4, i + 1);
                    continue;
                };
                mod_unwind74(st, fb);
                st_set(st, 17, rootbase);
                return 4294967297;
            };
            let forig: u64 = scratch_get(st, fb + 1);
            let corig: u64 = mod_child_orig(st, forig, ck, ca, cb);
            if st_get(st, 34) != 0 {
                mod_unwind74(st, fb);
                st_set(st, 17, rootbase);
                return 4294967297;
            };
            let fdepth: u64 = scratch_get(st, fb + 2);
            if fdepth + 1 >= st_get(st, 126) {
                runtime_err_msg(st, 64, 0, 0);
                mod_unwind74(st, fb);
                st_set(st, 17, rootbase);
                return 4294967297;
            };
            let base: u64 = st_get(st, 17);
            if base + 16 > 8388608 {
                runtime_err_msg(st, 64, 0, 0);
                mod_unwind74(st, fb);
                st_set(st, 17, rootbase);
                return 4294967297;
            };
            let sw0: u64 = st_get(st, 74);
            st_set(st, 74, 0);
            sd64(scratch_buf(st), fb + 10, ck);
            sd64(scratch_buf(st), fb + 11, ca);
            sd64(scratch_buf(st), fb + 12, cb);
            sd64(scratch_buf(st), fb + 13, sw0);
            sd64(scratch_buf(st), fb + 4, i + 1);
            sd64(scratch_buf(st), base, child);
            sd64(scratch_buf(st), base + 1, corig);
            sd64(scratch_buf(st), base + 2, fdepth + 1);
            sd64(scratch_buf(st), base + 3, 0);
            sd64(scratch_buf(st), base + 4, 0);
            sd64(scratch_buf(st), base + 5, base + 16);
            sd64(scratch_buf(st), base + 6, fb);
            sd64(scratch_buf(st), base + 7, 0);
            sd64(scratch_buf(st), base + 8, 0);
            sd64(scratch_buf(st), base + 9, 0);
            sd64(scratch_buf(st), base + 10, 0);
            sd64(scratch_buf(st), base + 11, 0);
            sd64(scratch_buf(st), base + 12, 0);
            sd64(scratch_buf(st), base + 13, 0);
            sd64(scratch_buf(st), base + 14, ghead);
            sd64(scratch_buf(st), base + 15, child);
            st_set(st, 17, base + 16);
            fb = base;
            continue;
        };
        if phase == 2 {
            let sub: u64 = scratch_get(st, fb + 8);
            let sw: u64 = scratch_get(st, fb + 9);
            let ck: u64 = scratch_get(st, fb + 10);
            let ca: u64 = scratch_get(st, fb + 11);
            let cb: u64 = scratch_get(st, fb + 12);
            st_set(st, 74, scratch_get(st, fb + 13));
            let cur: u64 = scratch_get(st, fb);
            let present: u64 = 0;
            let ct: u64 = 0; LOAD64_AT(ct, OFFSET_PTR(OFFSET_PTR(st, 4096), (cur * 4 + 0) * 8));
            if ck == 0 && ct == 6 {
                if obj_field_found(st, cur, OFFSET_PTR(strs_buf(st), node_get(st, ca, 1)), node_get(st, ca, 2)) != 0 { present = 1; };
            };
            if ck == 1 && ct == 5 {
                let ridx2: i64 = comp_resolved_idx(st, cur, ca);
                if ridx2 >= 0 && ridx2 < (node_get(st, cur, 2) as i64) { present = 1; };
            };
            if ck == 2 && ct == 5 { present = 1; };
            if present == 0 && (sub == 4294967296 || (sw != 0 && sub == st_get(st, 35))) {
                st_set(st, 74, 1);
                sd64(scratch_buf(st), fb + 7, 1);
                continue;
            };
            let nv: u64 = mod_rebuild(st, cur, ck, ca, cb, sub);
            if nv == 4294967297 {
                mod_unwind74(st, fb);
                st_set(st, 17, rootbase);
                return 4294967297;
            };
            sd64(scratch_buf(st), fb, nv);
            sd64(scratch_buf(st), fb + 7, 1);
            continue;
        };
    }
    st_set(st, 17, rootbase);
    return 4294967297;
}
'''
s2 = s[:start] + new + s[end:]
open(path, "w").write(s2)
print("patched: old %d chars -> new %d chars" % (len(old), len(new)))
