p = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq.sla"
s = open(p).read()

# muse 58648 ruling A: runs band (ord88 but not ord97) with lmax > 48
# routes merge; ord97 with lmax > 48 must also pass the lag-cpl test
# instead of taking radix unconditionally (stage-1 sampling can push
# short-block runs inputs over the 97 line).
old1 = """            if g_ord88 != 0 && lmax <= 36 { use_radix = 1; };
            if g_ord97 != 0 { use_radix = 1; };
            if g_ord88 != 0 && use_radix == 0 {"""
new1 = """            if g_ord88 != 0 && lmax <= 36 { use_radix = 1; };
            if g_ord97 != 0 && lmax <= 48 { use_radix = 1; };
            if g_ord88 != 0 && use_radix == 0 && (lmax <= 48 || g_ord97 != 0) {"""
assert s.count(old1) == 1, s.count(old1)
s = s.replace(old1, new1)

old2 = """    // Radix when lmax <= 20 (wins or neutral even shuffled), or
    // orderedness >= 0.88 with (lmax <= 36, or orderedness >=
    // 0.97, or lag-cpl >= lmax - 4). Small inputs (pc < 4096)"""
new2 = """    // Radix when lmax <= 20 (wins or neutral even shuffled), or
    // orderedness >= 0.88 with (lmax <= 36, or orderedness >=
    // 0.97 with lmax <= 48, or lag-cpl >= lmax - 4). The runs
    // band (0.88 <= orderedness < 0.97) with lmax > 48 routes
    // merge, and orderedness >= 0.97 with lmax > 48 must pass
    // the lag test (muse 58648 ruling A). Small inputs (pc < 4096)"""
assert s.count(old2) == 1, s.count(old2)
s = s.replace(old2, new2)

open(p, "w").write(s)
print("patched ruling-A")
