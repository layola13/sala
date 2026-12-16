import pathlib
p = pathlib.Path('/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq.sla')
s = p.read_text(encoding='utf-8')
start = s.index('fn eval(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {')
end = s.index('fn eval_rec(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {', start)
new = """fn eval_weight(st: ptr, ast: u64) -> u64 {
    let kind: u64 = 0; LOAD64_AT(kind, OFFSET_PTR(OFFSET_PTR(st, 1207963648), (ast * 4 + 0) * 8));
    if kind == 20 || kind == 22 || kind == 23 || kind == 24 { return 100; };
    if kind == 5 { return 97; };
    if kind == 21 { return 130; };
    if kind == 33 { return 120; };
    if kind == 11 || kind == 25 || kind == 6 { return 89; };
    if kind == 10 { return 104; };
    if kind == 32 || kind == 40 { return 50; };
    return 95;
}

fn eval(st: ptr, ast: u64, val: u64, outsel: u64) -> i32 {
    if st_get(st, 114) != 0 && st_get(st, 102) >= st_get(st, 114) { return runtime_err_msg(st, 64, 0, 0); };
    if st_get(st, 119) != 0 && st_get(st, 118) >= st_get(st, 119) { return runtime_err_msg(st, 64, 0, 0); };
    let w: u64 = eval_weight(st, ast);
    st_set(st, 102, st_get(st, 102) + 1);
    st_set(st, 118, st_get(st, 118) + w);
    let r: i32 = eval_rec(st, ast, val, outsel);
    st_set(st, 118, st_get(st, 118) - w);
    st_set(st, 102, st_get(st, 102) - 1);
    return r;
}

"""
s = s[:start] + new + s[end:]
p.write_text(s, encoding='utf-8')
print('PATCH5_OK')
