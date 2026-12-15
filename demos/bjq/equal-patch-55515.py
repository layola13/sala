#!/usr/bin/env python3
# sajq equal-family explicit-stack patch (muse 55515).
# Replaces recursive values_equal/values_equal_rec with an iterative
# frame-stack version on the scratch region (slot123 top, slot124 cap),
# mirroring the print (slot120/104) and ser (slot122/105) patterns.
# Scalar leaf comparison is copied from cmp_values_rec tx==3/tx==4 so
# equal no longer routes through the cmp depth guard (slot97/106).
import pathlib

P = pathlib.Path(__file__).with_name("sajq.sla")
s = P.read_text(encoding="utf-8")

start = s.index("// Deep equality for ==/!= and array difference")
end = s.index("\nfn eval_literal", start)
old = s[start:end]
assert "fn values_equal_rec" in old and "fn values_equal(" in old

new = '''// Deep equality for ==/!= and array difference: NaN is unequal to
// everything including itself (bjq/jq agree), while ordering cmp places
// NaN below all numbers with NaN~NaN at the same position (bjq).
// Explicit-stack version (muse 55515): frames of 5 scratch entries
// (x, y, child index, depth, prev frame base) chained from slot123,
// depth cap slot124 mirroring print/ser. Scalar leaves compare inline
// so equal no longer consumes the cmp guard budget (slot97/106).
fn scalar_equal(st: ptr, x: u64, y: u64, tx: u64) -> i32 {
    if tx == 3 {
        if bits_is_nan(num_bits_of(st, x)) != 0 { return 0; };
        if bits_is_nan(num_bits_of(st, y)) != 0 { return 0; };
        if node_get(st, x, 3) == 4 || node_get(st, y, 3) == 4 {
            if num_cmp(num_bits_of(st, x), num_bits_of(st, y)) == 0 { return 1; };
            return 0;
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
        if cmp_number(OFFSET_PTR(abase, aoff), aend - aoff, OFFSET_PTR(bbase, boff), bend - boff) == 0 { return 1; };
        return 0;
    };
    if tx == 4 {
        let aoff: u64 = 0; LOAD64_AT(aoff, OFFSET_PTR(OFFSET_PTR(st, 4096), (x * 4 + 1) * 8));
        let alen: u64 = 0; LOAD64_AT(alen, OFFSET_PTR(OFFSET_PTR(st, 4096), (x * 4 + 2) * 8));
        let boff: u64 = 0; LOAD64_AT(boff, OFFSET_PTR(OFFSET_PTR(st, 4096), (y * 4 + 1) * 8));
        let blen: u64 = 0; LOAD64_AT(blen, OFFSET_PTR(OFFSET_PTR(st, 4096), (y * 4 + 2) * 8));
        if alen != blen { return 0; };
        if bytes_eq(OFFSET_PTR(strs_buf(st), aoff), OFFSET_PTR(strs_buf(st), boff), alen) != 0 { return 1; };
        return 0;
    };
    return 1;
}

fn values_equal(st: ptr, x: u64, y: u64) -> i32 {
    if st_get(st, 34) != 0 { return 0; };
    let rootbase: u64 = st_get(st, 17);
    if rootbase + 5 > 8388608 { return runtime_err_msg(st, 64, 0, 0); };
    sd64(scratch_buf(st), rootbase, x);
    sd64(scratch_buf(st), rootbase + 1, y);
    sd64(scratch_buf(st), rootbase + 2, 0);
    sd64(scratch_buf(st), rootbase + 3, 0);
    sd64(scratch_buf(st), rootbase + 4, 8388608);
    st_set(st, 17, rootbase + 5);
    st_set(st, 123, rootbase);
    while st_get(st, 123) != 8388608 {
        let fb: u64 = st_get(st, 123);
        let fx: u64 = scratch_get(st, fb);
        let fy: u64 = scratch_get(st, fb + 1);
        let i: u64 = scratch_get(st, fb + 2);
        let fdepth: u64 = scratch_get(st, fb + 3);
        let tx: u64 = node_get(st, fx, 0);
        let ty: u64 = node_get(st, fy, 0);
        if tx != ty {
            st_set(st, 17, rootbase);
            st_set(st, 123, 8388608);
            return 0;
        };
        if tx < 5 {
            if scalar_equal(st, fx, fy, tx) == 0 {
                st_set(st, 17, rootbase);
                st_set(st, 123, 8388608);
                return 0;
            };
            st_set(st, 123, scratch_get(st, fb + 4));
            st_set(st, 17, fb);
        };
        if tx >= 5 {
            if fdepth >= st_get(st, 124) {
                st_set(st, 17, rootbase);
                st_set(st, 123, 8388608);
                return runtime_err_msg(st, 64, 0, 0);
            };
            let count: u64 = node_get(st, fx, 2);
            if count != node_get(st, fy, 2) {
                st_set(st, 17, rootbase);
                st_set(st, 123, 8388608);
                return 0;
            };
            if i < count {
                sd64(scratch_buf(st), fb + 2, i + 1);
                let cx: u64 = 0;
                let cy: u64 = 0;
                if tx == 5 {
                    cx = ld64(childs_buf(st), node_get(st, fx, 1) + i);
                    cy = ld64(childs_buf(st), node_get(st, fy, 1) + i);
                };
                if tx == 6 {
                    let xs: u64 = node_get(st, fx, 1);
                    let ys: u64 = node_get(st, fy, 1);
                    let koff: u64 = ld64(pairs_buf(st), (xs + i) * 3);
                    let klen: u64 = ld64(pairs_buf(st), (xs + i) * 3 + 1);
                    let kp: ptr = OFFSET_PTR(strs_buf(st), koff);
                    let found: i32 = 0;
                    let j: u64 = 0;
                    while j < count {
                        let ykoff: u64 = ld64(pairs_buf(st), (ys + j) * 3);
                        let yklen: u64 = ld64(pairs_buf(st), (ys + j) * 3 + 1);
                        if yklen == klen && bytes_eq(OFFSET_PTR(strs_buf(st), ykoff), kp, klen) != 0 { found = 1; };
                        j = j + 1;
                    }
                    if found == 0 {
                        st_set(st, 17, rootbase);
                        st_set(st, 123, 8388608);
                        return 0;
                    };
                    cx = ld64(pairs_buf(st), (xs + i) * 3 + 2);
                    cy = obj_field(st, fy, kp, klen);
                };
                let base: u64 = st_get(st, 17);
                if base + 5 > 8388608 {
                    st_set(st, 17, rootbase);
                    st_set(st, 123, 8388608);
                    return runtime_err_msg(st, 64, 0, 0);
                };
                sd64(scratch_buf(st), base, cx);
                sd64(scratch_buf(st), base + 1, cy);
                sd64(scratch_buf(st), base + 2, 0);
                sd64(scratch_buf(st), base + 3, fdepth + 1);
                sd64(scratch_buf(st), base + 4, fb);
                st_set(st, 17, base + 5);
                st_set(st, 123, base);
            };
            if i >= count {
                st_set(st, 123, scratch_get(st, fb + 4));
                st_set(st, 17, fb);
            };
        };
    }
    st_set(st, 17, rootbase);
    return 1;
}
'''

s = s[:start] + new + s[end:]

cap_old = "st_set(st, 105, 1000000);"
assert s.count(cap_old) == 2, s.count(cap_old)
s = s.replace(cap_old, cap_old + "\n        st_set(st, 124, 1000000);")

P.write_text(s, encoding="utf-8")
print("PATCH_OK old_len", len(old), "new_len", len(new))
