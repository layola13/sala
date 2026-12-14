#!/usr/bin/env python3
"""sajq seg3 prep-5: buf2 transform on top of prep-4 buffered output.

Base: /media/vdb/xiaohuoji-work/sajq-buf-proto-53354/sajq.sla (prep-4
product, checkpoint 14107d5). Two changes, print path only:

(a) Slot accesses in out_byte/out_bytes/out_flush/out_fill use the raw
    LOAD64_AT/STORE64_AT inline form (same shape as strs_byte) instead
    of st_get/st_set calls: slot 14 (strs_len), slot 93 (buffered
    length), slot 37 (out_file). out_zeros/out_indent go through a new
    out_fill that loads/stores slot 93 once per buffer chunk instead
    of once per byte.

(b) print_number no longer collects digits into scratch with
    scratch_push. The int and frac digit runs stay in the token span;
    total/lead are computed by offset arithmetic and digit runs are
    emitted with out_span_digits (at most two out_bytes segments,
    split at the int/frac boundary). The old scratch capacity
    semantics are replicated exactly: collection truncated at scratch
    capacity 2097152 with err slot 34 set to 5, so total is capped at
    2097152 - mark when the full digit count would exceed it.
    print_i64_digits drops scratch too (divisor walk, same output,
    negative input still emits nothing).
"""
import pathlib

SRC = pathlib.Path("/media/vdb/xiaohuoji-work/sajq-buf-proto-53354/sajq.sla")
DST = pathlib.Path("/media/vdb/xiaohuoji-work/sajq-buf2-proto-53354/sajq.sla")
s = SRC.read_text(encoding="utf-8")

def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (old[:80], s.count(old))
    s = s.replace(old, new)

# --- (a) out_flush / out_bytes / out_byte inline slot access; out_digits
# --- replaced by out_span_digits + num_digit_at; out_zeros via out_fill ---
rep("""fn out_flush(st: ptr) -> i32 {
    let len: u64 = st_get(st, 93);
    if len > 0 {
        fwrite(OFFSET_PTR(st, 276824064), 1, len, out_file(st));
        st_set(st, 93, 0);
    };
    return 0;
}

fn out_bytes(st: ptr, buf: ptr, n: u64) -> i32 {
    if st_get(st, 14) >= 125824768 {
        fwrite(buf, 1, n, out_file(st));
        return 0;
    };
    if n >= 8388608 {
        out_flush(st);
        fwrite(buf, 1, n, out_file(st));
        return 0;
    };
    let len: u64 = st_get(st, 93);
    if len + n > 8388608 {
        out_flush(st);
        len = 0;
    };
    memcpy(OFFSET_PTR(OFFSET_PTR(st, 276824064), len), buf, n);
    st_set(st, 93, len + n);
    return 0;
}

fn out_byte(st: ptr, byte: u64) -> i32 {
    if st_get(st, 14) >= 125824768 {
        fputc(byte as i32, out_file(st));
        return 0;
    };
    let len: u64 = st_get(st, 93);
    if len >= 8388608 {
        out_flush(st);
        len = 0;
    };
    SET_BYTE(OFFSET_PTR(st, 276824064), len, byte);
    st_set(st, 93, len + 1);
    return 0;
}

fn out_digits(st: ptr, mark: u64, count: u64) -> i32 {
    if st_get(st, 14) >= 125824768 {
        let i: u64 = 0;
        while i < count {
            fputc(scratch_get(st, mark + i) as i32, out_file(st));
            i = i + 1;
        }
        return 0;
    };
    let done: u64 = 0;
    while done < count {
        let len: u64 = st_get(st, 93);
        if len >= 8388608 {
            out_flush(st);
            len = 0;
        };
        let space: u64 = 8388608 - len;
        let k: u64 = count - done;
        if k > space { k = space; };
        let i: u64 = 0;
        while i < k {
            SET_BYTE(OFFSET_PTR(st, 276824064), len + i, scratch_get(st, mark + done + i));
            i = i + 1;
        }
        st_set(st, 93, len + k);
        done = done + k;
    }
    return 0;
}

fn out_zeros(st: ptr, count: u64) -> i32 {
    let i: u64 = 0;
    while i < count {
        out_byte(st, 48);
        i = i + 1;
    }
    return 0;
}""",
"""fn out_flush(st: ptr) -> i32 {
    let _f1: u64 = 0; LOAD64_AT(_f1, OFFSET_PTR(st, 93 * 8));
    if _f1 > 0 {
        let _f2: u64 = 0; LOAD64_AT(_f2, OFFSET_PTR(st, 37 * 8));
        fwrite(OFFSET_PTR(st, 276824064), 1, _f1, _f2 as ptr);
        STORE64_AT(OFFSET_PTR(st, 93 * 8), 0);
    };
    return 0;
}

fn out_bytes(st: ptr, buf: ptr, n: u64) -> i32 {
    let _b1: u64 = 0; LOAD64_AT(_b1, OFFSET_PTR(st, 14 * 8));
    if _b1 >= 125824768 {
        let _b2: u64 = 0; LOAD64_AT(_b2, OFFSET_PTR(st, 37 * 8));
        fwrite(buf, 1, n, _b2 as ptr);
        return 0;
    };
    if n >= 8388608 {
        out_flush(st);
        let _b3: u64 = 0; LOAD64_AT(_b3, OFFSET_PTR(st, 37 * 8));
        fwrite(buf, 1, n, _b3 as ptr);
        return 0;
    };
    let _b4: u64 = 0; LOAD64_AT(_b4, OFFSET_PTR(st, 93 * 8));
    let len: u64 = _b4;
    if len + n > 8388608 {
        out_flush(st);
        len = 0;
    };
    memcpy(OFFSET_PTR(OFFSET_PTR(st, 276824064), len), buf, n);
    STORE64_AT(OFFSET_PTR(st, 93 * 8), len + n);
    return 0;
}

fn out_byte(st: ptr, byte: u64) -> i32 {
    let _o1: u64 = 0; LOAD64_AT(_o1, OFFSET_PTR(st, 14 * 8));
    if _o1 >= 125824768 {
        let _o2: u64 = 0; LOAD64_AT(_o2, OFFSET_PTR(st, 37 * 8));
        fputc(byte as i32, _o2 as ptr);
        return 0;
    };
    let _o3: u64 = 0; LOAD64_AT(_o3, OFFSET_PTR(st, 93 * 8));
    let len: u64 = _o3;
    if len >= 8388608 {
        out_flush(st);
        len = 0;
    };
    SET_BYTE(OFFSET_PTR(st, 276824064), len, byte);
    STORE64_AT(OFFSET_PTR(st, 93 * 8), len + 1);
    return 0;
}

fn out_fill(st: ptr, byte: u64, count: u64) -> i32 {
    let _l1: u64 = 0; LOAD64_AT(_l1, OFFSET_PTR(st, 14 * 8));
    if _l1 >= 125824768 {
        let _l2: u64 = 0; LOAD64_AT(_l2, OFFSET_PTR(st, 37 * 8));
        let i: u64 = 0;
        while i < count {
            fputc(byte as i32, _l2 as ptr);
            i = i + 1;
        }
        return 0;
    };
    let done: u64 = 0;
    while done < count {
        let _l3: u64 = 0; LOAD64_AT(_l3, OFFSET_PTR(st, 93 * 8));
        let len: u64 = _l3;
        if len >= 8388608 {
            out_flush(st);
            len = 0;
        };
        let space: u64 = 8388608 - len;
        let k: u64 = count - done;
        if k > space { k = space; };
        let i: u64 = 0;
        while i < k {
            SET_BYTE(OFFSET_PTR(st, 276824064), len + i, byte);
            i = i + 1;
        }
        STORE64_AT(OFFSET_PTR(st, 93 * 8), len + k);
        done = done + k;
    }
    return 0;
}

fn out_zeros(st: ptr, count: u64) -> i32 {
    return out_fill(st, 48, count);
}

fn num_digit_at(base: ptr, int_start: u64, int_end: u64, frac_start: u64, k: u64) -> u64 {
    if k < int_end - int_start { return AT_BYTE(base, int_start + k); };
    return AT_BYTE(base, frac_start + (k - (int_end - int_start)));
}

fn out_span_digits(st: ptr, base: ptr, int_start: u64, int_end: u64, frac_start: u64, from: u64, count: u64) -> i32 {
    let intlen: u64 = int_end - int_start;
    let done: u64 = 0;
    if from < intlen {
        let k: u64 = intlen - from;
        if k > count { k = count; };
        out_bytes(st, OFFSET_PTR(base, int_start + from), k);
        done = k;
    };
    if done < count {
        out_bytes(st, OFFSET_PTR(base, frac_start + (from + done - intlen)), count - done);
    };
    return 0;
}""")

# --- out_indent via out_fill ---
rep("""fn out_indent(st: ptr, depth: u64) -> i32 {
    let i: u64 = 0;
    while i < depth * 2 {
        out_byte(st, 32);
        i = i + 1;
    }
    return 0;
}""",
"""fn out_indent(st: ptr, depth: u64) -> i32 {
    return out_fill(st, 32, depth * 2);
}""")

# --- (b) print_number: span-based digit counting, no scratch collection ---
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
    while lead < total && scratch_get(st, mark + lead) == 48 { lead = lead + 1; }
    let fraclen: i64 = (frac_end - frac_start) as i64;
    // bjq decNumber range, mirroring ser_number.""",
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
    let i: u64 = 0;
    let fraclen: i64 = (frac_end - frac_start) as i64;
    // bjq decNumber range, mirroring ser_number.""")

# --- (b) print_number emission: scientific branch ---
rep("""        out_byte(st, scratch_get(st, mark + lead));
        if prec > 1 {
            out_byte(st, 46);
            out_digits(st, mark + lead + 1, prec - 1);
        };""",
"""        out_byte(st, num_digit_at(base, int_start, int_end, frac_start, lead));
        if prec > 1 {
            out_byte(st, 46);
            out_span_digits(st, base, int_start, int_end, frac_start, lead + 1, prec - 1);
        };""")

# --- (b) print_number emission: exp10 >= 0 ---
rep("""    if exp10 >= 0 {
        out_digits(st, mark + lead, prec);
        out_zeros(st, exp10 as u64);""",
"""    if exp10 >= 0 {
        out_span_digits(st, base, int_start, int_end, frac_start, lead, prec);
        out_zeros(st, exp10 as u64);""")

# --- (b) print_number emission: point > 0 ---
rep("""    if point > 0 {
        out_digits(st, mark + lead, point as u64);
        out_byte(st, 46);
        out_digits(st, mark + lead + (point as u64), prec - (point as u64));""",
"""    if point > 0 {
        out_span_digits(st, base, int_start, int_end, frac_start, lead, point as u64);
        out_byte(st, 46);
        out_span_digits(st, base, int_start, int_end, frac_start, lead + (point as u64), prec - (point as u64));""")

# --- (b) print_number emission: point <= 0 tail ---
rep("""    out_zeros(st, (0 - point) as u64);
    out_digits(st, mark + lead, prec);""",
"""    out_zeros(st, (0 - point) as u64);
    out_span_digits(st, base, int_start, int_end, frac_start, lead, prec);""")

# --- (b) print_i64_digits: divisor walk, no scratch ---
rep("""fn print_i64_digits(st: ptr, v: i64) -> i32 {
    let mark: u64 = st_get(st, 17);
    let tmp: i64 = v;
    if tmp == 0 {
        out_byte(st, 48);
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
        out_byte(st, scratch_get(st, mark + i));
    }
    st_set(st, 17, mark);
    return 0;
}""",
"""fn print_i64_digits(st: ptr, v: i64) -> i32 {
    if v == 0 {
        out_byte(st, 48);
        return 0;
    };
    if v < 0 { return 0; };
    let d: i64 = 1;
    while d <= v / 10 { d = d * 10; }
    while d > 0 {
        out_byte(st, 48 + ((v / d) % 10) as u64);
        d = d / 10;
    }
    return 0;
}""")

DST.parent.mkdir(parents=True, exist_ok=True)
DST.write_text(s, encoding="utf-8")
print("buf2 transform ok, bytes:", len(s))
