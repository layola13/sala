#!/usr/bin/env python3
"""sajq seg3 prep-4: buffered segment output prototype transform.

Base: sajq-inline.sla (accessor-inline prototype, checkpoint c78dc11).
Changes (print path only):
- out_byte/out_bytes append to an 8MiB output buffer carved from the strs
  region tail (strs offset 125829120, arena offset 276824064); slot 93 is
  the buffered length (init zeroes slots 0..127). Buffered mode only while
  strs_len < 125824768 so num_fmt scratch writes at strs_len stay clear of
  the buffer; otherwise direct fputc/fwrite fallback.
- out_flush writes the buffer to the current out_file. Flush points:
  end of print_result2 (every return path), before the stderr error-value
  switch and after printing to stderr, before fflush sites in
  eval_and_print nulerr path, help/version exits, and sajq_run final fflush.
- print_escaped emits plain byte runs via one out_bytes (memcpy) instead of
  per-byte fputc; escape bytes keep the original branch chain.
- print_number digit runs and zero runs emit via out_digits/out_zeros
  (direct stores into the output buffer, one call per run).
- print_value null literal drops the scratch dance for direct out_byte x4.
"""
import pathlib, sys

SRC = pathlib.Path("/media/vdb/xiaohuoji-work/sajq-inline-proto-53354/sajq-inline.sla")
DST = pathlib.Path("/media/vdb/xiaohuoji-work/sajq-buf-proto-53354/sajq.sla")
s = SRC.read_text(encoding="utf-8")

def rep(old, new, cnt=1):
    global s
    assert s.count(old) == cnt, (old[:80], s.count(old))
    s = s.replace(old, new)

# --- out_byte / out_bytes -> buffered versions + helpers ---
rep("""fn out_bytes(st: ptr, buf: ptr, n: u64) -> i32 {
    fwrite(buf, 1, n, out_file(st));
    return 0;
}

fn out_byte(st: ptr, byte: u64) -> i32 {
    fputc(byte as i32, out_file(st));
    return 0;
}""",
"""fn out_flush(st: ptr) -> i32 {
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
}""")

# --- print_escaped: plain-run segment writes ---
rep("""fn print_escaped(st: ptr, off: u64, n: u64) -> i32 {
    let sp: ptr = OFFSET_PTR(strs_buf(st), off);
    out_byte(st, 34);
    let i: u64 = 0;
    while i < n {
        let b: u64 = AT_BYTE(sp, i);""",
"""fn print_escaped(st: ptr, off: u64, n: u64) -> i32 {
    let sp: ptr = OFFSET_PTR(strs_buf(st), off);
    out_byte(st, 34);
    let i: u64 = 0;
    while i < n {
        let run_start: u64 = i;
        while i < n && AT_BYTE(sp, i) >= 32 && AT_BYTE(sp, i) != 34 && AT_BYTE(sp, i) != 92 && AT_BYTE(sp, i) != 127 {
            i = i + 1;
        }
        if i > run_start {
            out_bytes(st, OFFSET_PTR(sp, run_start), i - run_start);
        };
        if i >= n { out_byte(st, 34); return 0; };
        let b: u64 = AT_BYTE(sp, i);""")

# --- print_number: zero-run in zero case ---
rep("""        if zexp < 0 && zexp >= 0 - 6 {
            out_byte(st, 46);
            let z: i64 = 0 - zexp;
            let zi: i64 = 0;
            while zi < z {
                out_byte(st, 48);
                zi = zi + 1;
            }
        };""",
"""        if zexp < 0 && zexp >= 0 - 6 {
            out_byte(st, 46);
            out_zeros(st, (0 - zexp) as u64);
        };""")

# --- print_number: scientific frac digits run ---
rep("""        out_byte(st, scratch_get(st, mark + lead));
        if prec > 1 {
            out_byte(st, 46);
            i = 1;
            while i < prec {
                out_byte(st, scratch_get(st, mark + lead + i));
                i = i + 1;
            }
        };""",
"""        out_byte(st, scratch_get(st, mark + lead));
        if prec > 1 {
            out_byte(st, 46);
            out_digits(st, mark + lead + 1, prec - 1);
        };""")

# --- print_number: exp10 >= 0 digits + zeros ---
rep("""    if exp10 >= 0 {
        i = 0;
        while i < prec {
            out_byte(st, scratch_get(st, mark + lead + i));
            i = i + 1;
        }
        let z: i64 = 0;
        while z < exp10 {
            out_byte(st, 48);
            z = z + 1;
        }
        st_set(st, 17, mark);
        return 0;
    };""",
"""    if exp10 >= 0 {
        out_digits(st, mark + lead, prec);
        out_zeros(st, exp10 as u64);
        st_set(st, 17, mark);
        return 0;
    };""")

# --- print_number: point > 0 ---
rep("""    if point > 0 {
        i = 0;
        while i < (point as u64) {
            out_byte(st, scratch_get(st, mark + lead + i));
            i = i + 1;
        }
        out_byte(st, 46);
        while i < prec {
            out_byte(st, scratch_get(st, mark + lead + i));
            i = i + 1;
        }
        st_set(st, 17, mark);
        return 0;
    };""",
"""    if point > 0 {
        out_digits(st, mark + lead, point as u64);
        out_byte(st, 46);
        out_digits(st, mark + lead + (point as u64), prec - (point as u64));
        st_set(st, 17, mark);
        return 0;
    };""")

# --- print_number: point <= 0 tail ---
rep("""    out_byte(st, 48);
    out_byte(st, 46);
    let z: i64 = 0 - point;
    let zi: i64 = 0;
    while zi < z {
        out_byte(st, 48);
        zi = zi + 1;
    }
    i = 0;
    while i < prec {
        out_byte(st, scratch_get(st, mark + lead + i));
        i = i + 1;
    }
    st_set(st, 17, mark);
    return 0;
}""",
"""    out_byte(st, 48);
    out_byte(st, 46);
    out_zeros(st, (0 - point) as u64);
    out_digits(st, mark + lead, prec);
    st_set(st, 17, mark);
    return 0;
}""")

# --- print_value null literal ---
rep("""    if t == 0 {
        let mark: u64 = st_get(st, 17);
        scratch_push(st, 110);
        scratch_push(st, 117);
        scratch_push(st, 108);
        scratch_push(st, 108);
        let i: u64 = 0;
        while i < 4 {
            out_byte(st, scratch_get(st, mark + i));
            i = i + 1;
        }
        st_set(st, 17, mark);
        return 0;
    };""",
"""    if t == 0 {
        out_byte(st, 110);
        out_byte(st, 117);
        out_byte(st, 108);
        out_byte(st, 108);
        return 0;
    };""")

# --- flush at every print_result2 return path ---
rep("""            out_bytes(st, sp, n);
            out_byte(st, 0);
            return 0;
        };
        print_value(st, v, 0);
        out_byte(st, 0);
        return 0;
    };
    if flags % 8 >= 4 {
        if t == 4 {
            out_bytes(st, OFFSET_PTR(strs_buf(st), node_get(st, v, 1)), node_get(st, v, 2));
            return 0;
        };
        print_value(st, v, 0);
        return 0;
    };
    if t == 4 && flags % 4 >= 2 {
        out_bytes(st, OFFSET_PTR(strs_buf(st), node_get(st, v, 1)), node_get(st, v, 2));
        out_byte(st, 10);
        return 0;
    };
    print_value(st, v, 0);
    out_byte(st, 10);
    return 0;
}""",
"""            out_bytes(st, sp, n);
            out_byte(st, 0);
            out_flush(st);
            return 0;
        };
        print_value(st, v, 0);
        out_byte(st, 0);
        out_flush(st);
        return 0;
    };
    if flags % 8 >= 4 {
        if t == 4 {
            out_bytes(st, OFFSET_PTR(strs_buf(st), node_get(st, v, 1)), node_get(st, v, 2));
            out_flush(st);
            return 0;
        };
        print_value(st, v, 0);
        out_flush(st);
        return 0;
    };
    if t == 4 && flags % 4 >= 2 {
        out_bytes(st, OFFSET_PTR(strs_buf(st), node_get(st, v, 1)), node_get(st, v, 2));
        out_byte(st, 10);
        out_flush(st);
        return 0;
    };
    print_value(st, v, 0);
    out_byte(st, 10);
    out_flush(st);
    return 0;
}""")

# --- nulerr path: flush buffer before fflush/err_msg ---
rep("""            stop = 1;
            fflush(out_file(st));
            err_msg(5);""",
"""            stop = 1;
            out_flush(st);
            fflush(out_file(st));
            err_msg(5);""")

# --- error-value stderr switch: flush before switch and after print ---
rep("""        let ev: u64 = st_get(st, 56) - 1;
        fflush(out_file(st));
        err_error_prefix();""",
"""        let ev: u64 = st_get(st, 56) - 1;
        out_flush(st);
        fflush(out_file(st));
        err_error_prefix();""")

rep("""            print_value(st, ev, 0);
            fflush(standard_error());""",
"""            print_value(st, ev, 0);
            out_flush(st);
            fflush(standard_error());""")

# --- help / version exits ---
rep("""    if st_get(st, 75) != 0 {
        out_bytes(st, help_text_ptr(), strlen(help_text_ptr()));
        fflush(standard_output());""",
"""    if st_get(st, 75) != 0 {
        out_bytes(st, help_text_ptr(), strlen(help_text_ptr()));
        out_flush(st);
        fflush(standard_output());""")

rep("""    if st_get(st, 76) != 0 {
        out_bytes(st, version_text_ptr(), strlen(version_text_ptr()));
        fflush(standard_output());""",
"""    if st_get(st, 76) != 0 {
        out_bytes(st, version_text_ptr(), strlen(version_text_ptr()));
        out_flush(st);
        fflush(standard_output());""")

# --- final fflush in sajq_run ---
rep("""    fflush(standard_output());
    return final_status(st);""",
"""    out_flush(st);
    fflush(standard_output());
    return final_status(st);""")

DST.parent.mkdir(parents=True, exist_ok=True)
DST.write_text(s, encoding="utf-8")
print("transform ok, bytes:", len(s))
