p = "/media/vdb/xiaohuoji-work/sci-sajq-53354/demos/bjq/sajq.sla"
s = open(p).read()
old = """    let use_radix: u64 = 0;
    if pc >= 512 && lmax <= 24 && lmax > 16 { use_radix = 1; };"""
assert s.count(old) == 1, s.count(old)
new = """    // muse 58351 order gate (pricing 58351, three rounds, paired
    // CPU radix vs merge): radix cost is order-independent, merge
    // cost grows with input orderedness because merge heads become
    // rank-neighbours whose comparisons scan long shared prefixes.
    // Shuffled inputs make radix lose monotonically with lmax
    // (cp26 1.182, cp54 1.369, cp120 1.718); ordered inputs make
    // radix win at every priced length (rev/near/runs 0.71..0.94).
    // Two sampled metrics decide: orderedness max(asc,desc) over
    // sampled adjacencies, and mean common-prefix length of key
    // pairs at lag 64 (rank-proximity proxy separating near-sorted
    // inputs from short shuffled runs at equal orderedness).
    // Radix when lmax <= 20 (wins or neutral even shuffled), or
    // orderedness >= 0.88 with (lmax <= 40, or orderedness >=
    // 0.97, or lag-cpl >= lmax - 4). Small inputs (pc < 4096)
    // keep the previous cap24 rule so sampling cost stays
    // negligible. The presorted scan above already returned
    // identity for fully sorted inputs.
    let use_radix: u64 = 0;
    if pc >= 512 && pc < 4096 {
        if lmax <= 24 && lmax > 16 { use_radix = 1; };
    };
    if pc >= 4096 {
        if lmax <= 20 { use_radix = 1; };
        if lmax > 20 {
            let g_samp: u64 = pc / 8;
            if g_samp > 1024 { g_samp = 1024; };
            if g_samp < 128 { g_samp = 128; };
            let g_step: u64 = pc / g_samp;
            if g_step == 0 { g_step = 1; };
            let g_asc: u64 = 0;
            let g_desc: u64 = 0;
            let g_i: u64 = 0;
            while g_i + 1 < pc {
                let g_ap: u64 = 0;
                let g_bp: u64 = 0;
                LOAD64_AT(g_ap, OFFSET_PTR(sb, (pfx_base + g_i) * 8));
                LOAD64_AT(g_bp, OFFSET_PTR(sb, (pfx_base + g_i + 1) * 8));
                let g_c: i64 = 0;
                if g_ap < g_bp { g_c = 0 - 1; };
                if g_ap > g_bp { g_c = 1; };
                if g_ap == g_bp {
                    let g_ao: u64 = 0;
                    let g_an: u64 = 0;
                    let g_bo: u64 = 0;
                    let g_bn: u64 = 0;
                    LOAD64_AT(g_ao, OFFSET_PTR(pb, ((ps + g_i) * 3) * 8));
                    LOAD64_AT(g_an, OFFSET_PTR(pb, ((ps + g_i) * 3 + 1) * 8));
                    LOAD64_AT(g_bo, OFFSET_PTR(pb, ((ps + g_i + 1) * 3) * 8));
                    LOAD64_AT(g_bn, OFFSET_PTR(pb, ((ps + g_i + 1) * 3 + 1) * 8));
                    g_c = str_cmp_span(st, g_ao, g_an, g_bo, g_bn);
                };
                if g_c < 0 { g_asc = g_asc + 1; };
                if g_c > 0 { g_desc = g_desc + 1; };
                g_i = g_i + g_step;
            }
            let g_tot: u64 = g_asc + g_desc;
            let g_max: u64 = g_asc;
            if g_desc > g_max { g_max = g_desc; };
            let g_ord88: u64 = 0;
            let g_ord97: u64 = 0;
            if g_tot > 0 && g_max * 100 >= g_tot * 88 { g_ord88 = 1; };
            if g_tot > 0 && g_max * 100 >= g_tot * 97 { g_ord97 = 1; };
            if g_ord88 != 0 && lmax <= 40 { use_radix = 1; };
            if g_ord97 != 0 { use_radix = 1; };
            if g_ord88 != 0 && use_radix == 0 {
                let g_lag: u64 = 64;
                let g_lstep: u64 = (pc - g_lag) / g_samp;
                if g_lstep == 0 { g_lstep = 1; };
                let g_lsum: u64 = 0;
                let g_lcnt: u64 = 0;
                let g_j: u64 = 0;
                while g_j + g_lag < pc {
                    let g_ao2: u64 = 0;
                    let g_an2: u64 = 0;
                    let g_bo2: u64 = 0;
                    let g_bn2: u64 = 0;
                    LOAD64_AT(g_ao2, OFFSET_PTR(pb, ((ps + g_j) * 3) * 8));
                    LOAD64_AT(g_an2, OFFSET_PTR(pb, ((ps + g_j) * 3 + 1) * 8));
                    LOAD64_AT(g_bo2, OFFSET_PTR(pb, ((ps + g_j + g_lag) * 3) * 8));
                    LOAD64_AT(g_bn2, OFFSET_PTR(pb, ((ps + g_j + g_lag) * 3 + 1) * 8));
                    let g_lim: u64 = g_an2;
                    if g_bn2 < g_lim { g_lim = g_bn2; };
                    let g_pos: u64 = 0;
                    let g_eq: u64 = 1;
                    while g_pos < g_lim && g_eq != 0 {
                        let g_ba: u64 = AT_BYTE(OFFSET_PTR(tb, g_ao2), g_pos);
                        let g_bb: u64 = AT_BYTE(OFFSET_PTR(tb, g_bo2), g_pos);
                        if g_ba == g_bb { g_pos = g_pos + 1; };
                        if g_ba != g_bb { g_eq = 0; };
                    }
                    g_lsum = g_lsum + g_pos;
                    g_lcnt = g_lcnt + 1;
                    g_j = g_j + g_lstep;
                }
                if g_lcnt > 0 && lmax >= 4 && g_lsum >= (lmax - 4) * g_lcnt { use_radix = 1; };
            };
        };
    };"""
s = s.replace(old, new)
open(p, "w").write(s)
print("patched")
