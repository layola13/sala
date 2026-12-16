#!/usr/bin/env python3
# sajq cmp-family explicit-stack patch (muse 55515 segment 2).
# Replaces cmp_values/cmp_values_rec recursion with an explicit frame
# stack on slot125 (cap slot126), mirroring the equal-family stack
# (slot123/124). Leaf number/string comparison is copied verbatim
# from cmp_values_rec so ordering semantics (type rank, NaN placement
# via num_cmp, sorted-key object order) are unchanged.
import sys

p = "sajq.sla"
s = open(p).read()

start = s.index("fn cmp_values(st: ptr, x: u64, y: u64) -> i64 {")
end_marker = "// Deep equality for ==/!= and array difference"
end = s.index(end_marker)
old = s[start:end]
assert "cmp_values_rec" in old and "slot97" not in old.replace(" ", "")

new = '''// Ordering comparison. Explicit-stack version (muse 55515 segment 2):
// frames of 6 scratch entries (x, y, child index, depth, prev frame
// base, object phase) chained from slot125, depth cap slot126
// mirroring equal/print/ser. Scalar leaves compare inline via
// scalar_cmp (copied from the former cmp_values_rec leaf branches),
// so ordering no longer consumes the old slot97/106 guard budget.
// Object frames run keys phase (sorted-key lexicographic) then a
// values phase, exactly as the recursive version did.
fn scalar_cmp(st: ptr, x: u64, y: u64, tx: u64) -> i64 {
    if tx == 3 {
        if node_get(st, x, 3) == 4 || node_get(st, y, 3) == 4 {
            let c2: i32 = num_cmp(num_bits_of(st, x), num_bits_of(st, y));
            return c2 as i64;
        };
        let aoff: u64 = 0; LOAD64_AT(aoff, OFFSET_PTR(OFFSET_PTR(st, 4096), (x * 4 + 1) * 8));
        let aend: u64 = 0; LOAD64_AT(aend, OFFSET_PTR(OFFSET_PTR(st, 4096), (x * 4 + 2) * 8));
        let boff: u64 = 0; LOAD64_AT(boff, OFFSET_PTR(OFFSET_PTR(st, 4096), (y * 4 + 1) * 8));
        let bend: u64 = 0; LOAD64_AT(bend, OFFSET_PTR(OFFSET_PTR(st, 4096), (y * 4 + 2) * 8));
        let abase: ptr = in_ptr(st);
        if node_get(st, x, 3) == 1 { abase = ftext_ptr(st); };
        if node_get(st, x, 3) == 2 { abase = strs_buf(st); };
        let bbase: ptr = in_ptr(st);
        if node_get(st, y, 3) == 1 { bbase = ftext_ptr(st); };
        if node_get(st, y, 3) == 2 { bbase = strs_buf(st); };
        let ap: ptr = OFFSET_PTR(abase, aoff);
        let bp: ptr = OFFSET_PTR(bbase, boff);
        let c: i32 = cmp_number(ap, aend - aoff, bp, bend - boff);
        return c as i64;
    };
    if tx == 4 {
        let aoff: u64 = 0; LOAD64_AT(aoff, OFFSET_PTR(OFFSET_PTR(st, 4096), (x * 4 + 1) * 8));
        let alen: u64 = 0; LOAD64_AT(alen, OFFSET_PTR(OFFSET_PTR(st, 4096), (x * 4 + 2) * 8));
        let boff: u64 = 0; LOAD64_AT(boff, OFFSET_PTR(OFFSET_PTR(st, 4096), (y * 4 + 1) * 8));
        let blen: u64 = 0; LOAD64_AT(blen, OFFSET_PTR(OFFSET_PTR(st, 4096), (y * 4 + 2) * 8));
        let ap: ptr = OFFSET_PTR(strs_buf(st), aoff);
        let bp: ptr = OFFSET_PTR(strs_buf(st), boff);
        let n: u64 = alen;
        if blen < n { n = blen; };
        let i: u64 = 0;
        while i < n {
            let ab: u64 = AT_BYTE(ap, i);
            let bb: u64 = AT_BYTE(bp, i);
            if ab < bb { return -1; };
            if ab > bb { return 1; };
            i = i + 1;
        }
        if alen < blen { return -1; };
        if alen > blen { return 1; };
        return 0;
    };
    return 0;
}

fn cmp_values(st: ptr, x: u64, y: u64) -> i64 {
    if st_get(st, 34) != 0 { return 0; };
    let rootbase: u64 = st_get(st, 17);
    if rootbase + 6 > 8388608 { runtime_err_msg(st, 64, 0, 0); return 0; };
    sd64(scratch_buf(st), rootbase, x);
    sd64(scratch_buf(st), rootbase + 1, y);
    sd64(scratch_buf(st), rootbase + 2, 0);
    sd64(scratch_buf(st), rootbase + 3, 0);
    sd64(scratch_buf(st), rootbase + 4, 8388608);
    sd64(scratch_buf(st), rootbase + 5, 0);
    st_set(st, 17, rootbase + 6);
    st_set(st, 125, rootbase);
    while st_get(st, 125) != 8388608 {
        let fb: u64 = st_get(st, 125);
        let fx: u64 = scratch_get(st, fb);
        let fy: u64 = scratch_get(st, fb + 1);
        let i: u64 = scratch_get(st, fb + 2);
        let fdepth: u64 = scratch_get(st, fb + 3);
        let phase: u64 = scratch_get(st, fb + 5);
        let tx: u64 = node_get(st, fx, 0);
        let ty: u64 = node_get(st, fy, 0);
        if tx != ty {
            st_set(st, 17, rootbase);
            st_set(st, 125, 8388608);
            if type_rank(tx) < type_rank(ty) { return -1; };
            return 1;
        };
        if tx < 5 {
            let c: i64 = scalar_cmp(st, fx, fy, tx);
            if c != 0 {
                st_set(st, 17, rootbase);
                st_set(st, 125, 8388608);
                return c;
            };
            st_set(st, 125, scratch_get(st, fb + 4));
            st_set(st, 17, fb);
        };
        if tx == 5 {
            if fdepth >= st_get(st, 126) {
                st_set(st, 17, rootbase);
                st_set(st, 125, 8388608);
                runtime_err_msg(st, 64, 0, 0);
                return 0;
            };
            let ac: u64 = node_get(st, fx, 2);
            let bc: u64 = node_get(st, fy, 2);
            let n: u64 = ac;
            if bc < n { n = bc; };
            if i < n {
                sd64(scratch_buf(st), fb + 2, i + 1);
                let cx: u64 = ld64(childs_buf(st), node_get(st, fx, 1) + i);
                let cy: u64 = ld64(childs_buf(st), node_get(st, fy, 1) + i);
                let base: u64 = st_get(st, 17);
                if base + 6 > 8388608 {
                    st_set(st, 17, rootbase);
                    st_set(st, 125, 8388608);
                    runtime_err_msg(st, 64, 0, 0);
                    return 0;
                };
                sd64(scratch_buf(st), base, cx);
                sd64(scratch_buf(st), base + 1, cy);
                sd64(scratch_buf(st), base + 2, 0);
                sd64(scratch_buf(st), base + 3, fdepth + 1);
                sd64(scratch_buf(st), base + 4, fb);
                sd64(scratch_buf(st), base + 5, 0);
                st_set(st, 17, base + 6);
                st_set(st, 125, base);
            };
            if i >= n {
                if ac < bc {
                    st_set(st, 17, rootbase);
                    st_set(st, 125, 8388608);
                    return -1;
                };
                if ac > bc {
                    st_set(st, 17, rootbase);
                    st_set(st, 125, 8388608);
                    return 1;
                };
                st_set(st, 125, scratch_get(st, fb + 4));
                st_set(st, 17, fb);
            };
        };
        if tx == 6 {
            if fdepth >= st_get(st, 126) {
                st_set(st, 17, rootbase);
                st_set(st, 125, 8388608);
                runtime_err_msg(st, 64, 0, 0);
                return 0;
            };
            let xc: u64 = node_get(st, fx, 2);
            let yc: u64 = node_get(st, fy, 2);
            let xs: u64 = node_get(st, fx, 1);
            let ys: u64 = node_get(st, fy, 1);
            if phase == 0 {
                let n: u64 = xc;
                if yc < n { n = yc; };
                if i < n {
                    let pi: u64 = obj_sorted_pair(st, fx, i);
                    let pj: u64 = obj_sorted_pair(st, fy, i);
                    let c: i64 = str_cmp_span(st, ld64(pairs_buf(st), (xs + pi) * 3), ld64(pairs_buf(st), (xs + pi) * 3 + 1), ld64(pairs_buf(st), (ys + pj) * 3), ld64(pairs_buf(st), (ys + pj) * 3 + 1));
                    if c != 0 {
                        st_set(st, 17, rootbase);
                        st_set(st, 125, 8388608);
                        return c;
                    };
                    sd64(scratch_buf(st), fb + 2, i + 1);
                };
                if i >= n {
                    if xc < yc {
                        st_set(st, 17, rootbase);
                        st_set(st, 125, 8388608);
                        return -1;
                    };
                    if xc > yc {
                        st_set(st, 17, rootbase);
                        st_set(st, 125, 8388608);
                        return 1;
                    };
                    sd64(scratch_buf(st), fb + 5, 1);
                    sd64(scratch_buf(st), fb + 2, 0);
                };
            };
            if phase == 1 {
                if i < xc {
                    sd64(scratch_buf(st), fb + 2, i + 1);
                    let pi2: u64 = obj_sorted_pair(st, fx, i);
                    let pj2: u64 = obj_sorted_pair(st, fy, i);
                    let cx: u64 = ld64(pairs_buf(st), (xs + pi2) * 3 + 2);
                    let cy: u64 = ld64(pairs_buf(st), (ys + pj2) * 3 + 2);
                    let base: u64 = st_get(st, 17);
                    if base + 6 > 8388608 {
                        st_set(st, 17, rootbase);
                        st_set(st, 125, 8388608);
                        runtime_err_msg(st, 64, 0, 0);
                        return 0;
                    };
                    sd64(scratch_buf(st), base, cx);
                    sd64(scratch_buf(st), base + 1, cy);
                    sd64(scratch_buf(st), base + 2, 0);
                    sd64(scratch_buf(st), base + 3, fdepth + 1);
                    sd64(scratch_buf(st), base + 4, fb);
                    sd64(scratch_buf(st), base + 5, 0);
                    st_set(st, 17, base + 6);
                    st_set(st, 125, base);
                };
                if i >= xc {
                    st_set(st, 125, scratch_get(st, fb + 4));
                    st_set(st, 17, fb);
                };
            };
        };
    }
    st_set(st, 17, rootbase);
    return 0;
}

'''
s = s[:start] + new + s[end:]

# cap init for slot126 next to slot124 in both stack-size branches
assert s.count("st_set(st, 124, 1000000);") == 2
s = s.replace("st_set(st, 124, 1000000);", "st_set(st, 124, 1000000);\n        st_set(st, 126, 1000000);")

open(p, "w").write(s)
print("patched ok")
