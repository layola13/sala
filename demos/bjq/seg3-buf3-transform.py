#!/usr/bin/env python3
"""sajq seg3 prep-7: buf3 transform on top of prep-5 buf2.

Base: /media/vdb/xiaohuoji-work/sajq-buf2-proto-53354/sajq.sla
(checkpoint 2fe9d4b). Serialize path only; print path untouched.

Prep-6 phase split showed the serialize phase carries the largest
single-cell gap vs LLVM (tostring increment buf2 1.2058s vs llvm
0.0866s, ~13.9x), consistent with ser_number still collecting digits
into scratch with scratch_push and emitting per byte through
strs_byte(scratch_get(...)). This transform mirrors the buf2
print_number change onto ser_number:

(a) ser_number no longer collects digits into scratch. total/lead
    come from offset arithmetic on the token span; the old scratch
    capacity semantics are replicated exactly (collection truncated
    at scratch capacity 2097152 with err slot 34 set to 5, total
    capped at 2097152 - mark).

(b) Digit emission uses ser_span_digits: at most two memcpy segments
    (int run, frac run) into the strs region. Cap semantics replicate
    per-byte strs_byte exactly: bytes past strs capacity 134217728
    are dropped with err slot 34 set to 5, the fitting prefix is
    written. Source span always ends at or before the append point
    (src==2 tokens live in strs below strs_len), so memcpy segments
    never overlap the destination.

(c) Zero runs (exp10 padding, point<=0 leading zeros, zero-branch
    fraction zeros) use ser_zeros: one slot load/store per call with
    the same clamped cap semantics, instead of one strs_byte call
    per zero.

(d) ser_i64_digits drops scratch (divisor walk, same output,
    negative input still emits nothing), mirroring print_i64_digits.

ser_digit_at duplicates num_digit_at because num_digit_at is defined
after ser_number in the file; the prototype avoids relying on
forward references.
"""
import pathlib

SRC = pathlib.Path("/media/vdb/xiaohuoji-work/sajq-buf2-proto-53354/sajq.sla")
DST = pathlib.Path("/media/vdb/xiaohuoji-work/sajq-buf3-proto-53354/sajq.sla")
s = SRC.read_text(encoding="utf-8")

def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (old[:80], s.count(old))
    s = s.replace(old, new)

# --- (b)+(c) helpers and (d) ser_i64_digits, defined before ser_number ---
rep("""fn ser_i64_digits(st: ptr, v: i64) -> i32 {
    let mark: u64 = st_get(st, 17);
    let tmp: i64 = v;
    if tmp == 0 {
        strs_byte(st, 48);
        return 0;
    };
    let n: u64 = 0;
    while tmp > 0 {
        scratch_push(st, 48 + ((tmp % 10) as u64));
        tmp = tmp / 10;
        n = n + 1;
    }
    let i: u64 = n;
    while i > 0 {
        i = i - 1;
        strs_byte(st, scratch_get(st, mark + i));
    }
    st_set(st, 17, mark);
    return 0;
}""",
"""fn ser_digit_at(base: ptr, int_start: u64, int_end: u64, frac_start: u64, k: u64) -> u64 {
    if k < int_end - int_start { return AT_BYTE(base, int_start + k); };
    return AT_BYTE(base, frac_start + (k - (int_end - int_start)));
}

// Bulk-append token digits [from, from+count) to strs in at most two
// memcpy segments. Replicates per-byte strs_byte cap semantics: the
// fitting prefix is written, bytes past strs capacity 134217728 are
// dropped with err slot 34 set to 5.
fn ser_span_digits(st: ptr, base: ptr, int_start: u64, int_end: u64, frac_start: u64, from: u64, count: u64) -> i32 {
    let len: u64 = st_get(st, 14);
    let room: u64 = 0;
    if len < 134217728 { room = 134217728 - len; };
    let k: u64 = count;
    if k > room { k = room; st_set(st, 34, 5); };
    if k == 0 { return 0; };
    let intlen: u64 = int_end - int_start;
    let done: u64 = 0;
    if from < intlen {
        let m: u64 = intlen - from;
        if m > k { m = k; };
        memcpy(OFFSET_PTR(strs_buf(st), len), OFFSET_PTR(base, int_start + from), m);
        done = m;
    };
    if done < k {
        memcpy(OFFSET_PTR(strs_buf(st), len + done), OFFSET_PTR(base, frac_start + (from + done - intlen)), k - done);
    };
    st_set(st, 14, len + k);
    return 0;
}

// Append n zero bytes to strs with one slot load/store and the same
// clamped cap semantics as ser_span_digits.
fn ser_zeros(st: ptr, n: u64) -> i32 {
    let len: u64 = st_get(st, 14);
    let room: u64 = 0;
    if len < 134217728 { room = 134217728 - len; };
    let k: u64 = n;
    if k > room { k = room; st_set(st, 34, 5); };
    let i: u64 = 0;
    while i < k {
        SET_BYTE(OFFSET_PTR(st, 150994944), len + i, 48);
        i = i + 1;
    }
    st_set(st, 14, len + k);
    return 0;
}

fn ser_i64_digits(st: ptr, v: i64) -> i32 {
    if v == 0 {
        strs_byte(st, 48);
        return 0;
    };
    if v < 0 { return 0; };
    let d: i64 = 1;
    while d <= v / 10 { d = d * 10; }
    while d > 0 {
        strs_byte(st, 48 + ((v / d) % 10) as u64);
        d = d / 10;
    }
    return 0;
}""")

# --- (a) ser_number collection: span arithmetic, no scratch ---
rep("""    // Collect digits (int then frac) into scratch, strip leading zeros.
    let mark: u64 = st_get(st, 17);
    let i: u64 = int_start;
    while i < int_end {
        scratch_push(st, AT_BYTE(base, i));
        i = i + 1;
    }
    i = frac_start;
    while i < frac_end {
        scratch_push(st, AT_BYTE(base, i));
        i = i + 1;
    }
    let total: u64 = st_get(st, 17) - mark;
    let lead: u64 = 0;
    while lead < total && scratch_get(st, mark + lead) == 48 { lead = lead + 1; }""",
"""    // Digits stay in the token span (int then frac); count and strip
    // leading zeros by offset arithmetic. total keeps the old scratch
    // collection cap semantics: truncated at scratch capacity 2097152
    // with err slot 34 set to 5.
    let mark: u64 = st_get(st, 17);
    let intlen: u64 = int_end - int_start;
    let total: u64 = intlen + (frac_end - frac_start);
    if mark + total > 2097152 {
        if mark >= 2097152 { total = 0; };
        if mark < 2097152 { total = 2097152 - mark; };
        st_set(st, 34, 5);
    };
    let lead: u64 = 0;
    while lead < total && lead < intlen && AT_BYTE(base, int_start + lead) == 48 { lead = lead + 1; }
    if lead >= intlen {
        while lead < total && AT_BYTE(base, frac_start + (lead - intlen)) == 48 { lead = lead + 1; }
    };
    let i: u64 = 0;""")

# --- (b) scientific emission ---
rep("""        strs_byte(st, scratch_get(st, mark + lead));
        if prec > 1 {
            strs_byte(st, 46);
            i = 1;
            while i < prec {
                strs_byte(st, scratch_get(st, mark + lead + i));
                i = i + 1;
            }
        };""",
"""        strs_byte(st, ser_digit_at(base, int_start, int_end, frac_start, lead));
        if prec > 1 {
            strs_byte(st, 46);
            ser_span_digits(st, base, int_start, int_end, frac_start, lead + 1, prec - 1);
        };""")

# --- (b)+(c) exp10 >= 0 emission ---
rep("""        i = 0;
        while i < prec {
            strs_byte(st, scratch_get(st, mark + lead + i));
            i = i + 1;
        }
        let z: i64 = 0;
        while z < exp10 {
            strs_byte(st, 48);
            z = z + 1;
        }""",
"""        ser_span_digits(st, base, int_start, int_end, frac_start, lead, prec);
        ser_zeros(st, exp10 as u64);""")

# --- (b) point > 0 emission ---
rep("""        i = 0;
        while i < (point as u64) {
            strs_byte(st, scratch_get(st, mark + lead + i));
            i = i + 1;
        }
        strs_byte(st, 46);
        while i < prec {
            strs_byte(st, scratch_get(st, mark + lead + i));
            i = i + 1;
        }""",
"""        ser_span_digits(st, base, int_start, int_end, frac_start, lead, point as u64);
        strs_byte(st, 46);
        ser_span_digits(st, base, int_start, int_end, frac_start, lead + (point as u64), prec - (point as u64));""")

# --- (b)+(c) point <= 0 tail emission ---
rep("""    let z: i64 = 0 - point;
    let zi: i64 = 0;
    while zi < z {
        strs_byte(st, 48);
        zi = zi + 1;
    }
    i = 0;
    while i < prec {
        strs_byte(st, scratch_get(st, mark + lead + i));
        i = i + 1;
    }""",
"""    ser_zeros(st, (0 - point) as u64);
    ser_span_digits(st, base, int_start, int_end, frac_start, lead, prec);""")

# --- (c) zero-branch fraction zeros ---
rep("""            strs_byte(st, 46);
            let z: i64 = 0 - zexp;
            let zi: i64 = 0;
            while zi < z {
                strs_byte(st, 48);
                zi = zi + 1;
            }""",
"""            strs_byte(st, 46);
            ser_zeros(st, (0 - zexp) as u64);""")

DST.write_text(s, encoding="utf-8")
print("buf3 sajq.sla written", len(s))
