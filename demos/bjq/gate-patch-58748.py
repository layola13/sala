p = "/media/vdb/xiaohuoji-work/sajq-resid-58748/demos/bjq/sajq.sla"
s = open(p).read()

# 1) small-pc band between cap24 branch and pc>=4096 gate; skip sampling when band already chose radix
old1 = """    if pc >= 512 && pc < 4096 {
        if lmax <= 24 && lmax > 16 { use_radix = 1; };
    };
    if pc >= 4096 {
        if lmax <= 20 { use_radix = 1; };"""
new1 = """    if pc >= 512 && pc < 4096 {
        if lmax <= 24 && lmax > 16 { use_radix = 1; };
    };
    // muse 58748 residuals: small-pc radix band. Paired pricing
    // (price2-58748) puts the shuffled radix/merge crossover at
    // pc*lmax near 1.3M (cp26 wins to 32768, cp54 to 16384);
    // merge fixed overheads dominate below it. The band also
    // requires mean lag-64 common prefix at least lmax/2 so
    // low-prefix shapes (mixedlen lagmean 11.7 at lmax 41,
    // merge wins 1.128 at n5000) stay on merge.
    if pc >= 512 && lmax > 24 && pc * lmax <= 1300000 && use_radix == 0 {
        let b_lag: u64 = 64;
        let b_lplan: u64 = 160;
        let b_lstep: u64 = (pc - b_lag) / b_lplan;
        if b_lstep == 0 { b_lstep = 1; };
        let b_lsum: u64 = 0;
        let b_lcnt: u64 = 0;
        let b_j: u64 = 0;
        while b_j + b_lag < pc {
            let b_ao: u64 = 0;
            let b_an: u64 = 0;
            let b_bo: u64 = 0;
            let b_bn: u64 = 0;
            LOAD64_AT(b_ao, OFFSET_PTR(pb, ((ps + b_j) * 3) * 8));
            LOAD64_AT(b_an, OFFSET_PTR(pb, ((ps + b_j) * 3 + 1) * 8));
            LOAD64_AT(b_bo, OFFSET_PTR(pb, ((ps + b_j + b_lag) * 3) * 8));
            LOAD64_AT(b_bn, OFFSET_PTR(pb, ((ps + b_j + b_lag) * 3 + 1) * 8));
            let b_lim: u64 = b_an;
            if b_bn < b_lim { b_lim = b_bn; };
            let b_pos: u64 = 0;
            let b_eq: u64 = 1;
            while b_pos < b_lim && b_eq != 0 {
                let b_ba: u64 = AT_BYTE(OFFSET_PTR(tb, b_ao), b_pos);
                let b_bb: u64 = AT_BYTE(OFFSET_PTR(tb, b_bo), b_pos);
                if b_ba == b_bb { b_pos = b_pos + 1; };
                if b_ba != b_bb { b_eq = 0; };
            }
            b_lsum = b_lsum + b_pos;
            b_lcnt = b_lcnt + 1;
            b_j = b_j + b_lstep;
        }
        if b_lcnt > 0 && b_lsum * 2 >= lmax * b_lcnt { use_radix = 1; };
    };
    if pc >= 4096 && use_radix == 0 {
        if lmax <= 20 { use_radix = 1; };"""
assert s.count(old1) == 1, s.count(old1)
s = s.replace(old1, new1)

# 2) drop direct-radix branches; lag test for every ord88 shape
old2 = """            if g_ord88 != 0 && lmax <= 36 { use_radix = 1; };
            if g_ord97 != 0 && lmax <= 48 { use_radix = 1; };
            if g_ord88 != 0 && use_radix == 0 && (lmax <= 48 || g_ord97 != 0) {"""
new2 = """            if g_ord88 != 0 && use_radix == 0 {"""
assert s.count(old2) == 1, s.count(old2)
s = s.replace(old2, new2)

# 3) meanrun branch after the lag block
old3 = """                if g_lcnt >= g_lplan && lmax >= 4 && g_lsum >= (lmax - 4) * g_lcnt { use_radix = 1; };
            };"""
new3 = """                if g_lcnt >= g_lplan && lmax >= 4 && g_lsum >= (lmax - 4) * g_lcnt { use_radix = 1; };
            };
            // muse 58748 residuals: lag-fail shapes split by mean
            // run length, which the 160-sample orderedness cannot
            // see (runs16-cp54 and runs32-cp54 both sample
            // orderedness 0.9812 and lagmean 55.1, yet merge wins
            // runs16 and radix wins runs32). 2048 sampled
            // adjacencies estimate majority-direction run length
            // as tot/breaks; radix when meanrun*3 >= lmax*2
            // (metrics-58740 + price-58740: 19/19 shapes routed
            // to their priced winner).
            if g_ord88 != 0 && use_radix == 0 {
                let m_step: u64 = pc / 2048;
                if m_step == 0 { m_step = 1; };
                let m_asc: u64 = 0;
                let m_desc: u64 = 0;
                let m_i: u64 = m_step / 2;
                while m_i + 1 < pc {
                    let m_ap: u64 = 0;
                    let m_bp: u64 = 0;
                    LOAD64_AT(m_ap, OFFSET_PTR(sb, (pfx_base + m_i) * 8));
                    LOAD64_AT(m_bp, OFFSET_PTR(sb, (pfx_base + m_i + 1) * 8));
                    let m_c: i64 = 0;
                    if m_ap < m_bp { m_c = 0 - 1; };
                    if m_ap > m_bp { m_c = 1; };
                    if m_ap == m_bp {
                        let m_ao: u64 = 0;
                        let m_an: u64 = 0;
                        let m_bo: u64 = 0;
                        let m_bn: u64 = 0;
                        LOAD64_AT(m_ao, OFFSET_PTR(pb, ((ps + m_i) * 3) * 8));
                        LOAD64_AT(m_an, OFFSET_PTR(pb, ((ps + m_i) * 3 + 1) * 8));
                        LOAD64_AT(m_bo, OFFSET_PTR(pb, ((ps + m_i + 1) * 3) * 8));
                        LOAD64_AT(m_bn, OFFSET_PTR(pb, ((ps + m_i + 1) * 3 + 1) * 8));
                        let m_lim: u64 = m_an;
                        if m_bn < m_lim { m_lim = m_bn; };
                        let m_pos: u64 = 8;
                        let m_eq: u64 = 1;
                        while m_pos < m_lim && m_eq != 0 {
                            let m_ba: u64 = AT_BYTE(OFFSET_PTR(tb, m_ao), m_pos);
                            let m_bb: u64 = AT_BYTE(OFFSET_PTR(tb, m_bo), m_pos);
                            if m_ba < m_bb { m_c = 0 - 1; m_eq = 0; };
                            if m_ba > m_bb { m_c = 1; m_eq = 0; };
                            if m_ba == m_bb { m_pos = m_pos + 1; };
                        }
                        if m_eq != 0 {
                            if m_an < m_bn { m_c = 0 - 1; };
                            if m_an > m_bn { m_c = 1; };
                        };
                    };
                    if m_c < 0 { m_asc = m_asc + 1; };
                    if m_c > 0 { m_desc = m_desc + 1; };
                    m_i = m_i + m_step;
                }
                let m_tot: u64 = m_asc + m_desc;
                let m_brk: u64 = m_asc;
                if m_desc < m_brk { m_brk = m_desc; };
                if m_brk == 0 { use_radix = 1; };
                if m_brk > 0 && m_tot * 3 >= lmax * 2 * m_brk { use_radix = 1; };
            };"""
assert s.count(old3) == 1, s.count(old3)
s = s.replace(old3, new3)

# 4) gate comment refresh
old4 = """    // Radix when lmax <= 20 (wins or neutral even shuffled), or
    // orderedness >= 0.88 with (lmax <= 36, or orderedness >=
    // 0.97 with lmax <= 48, or lag-cpl >= lmax - 4). The runs
    // band (0.88 <= orderedness < 0.97) with lmax > 48 routes
    // merge, and orderedness >= 0.97 with lmax > 48 must pass
    // the lag test (muse 58648 ruling A). Small inputs (pc < 4096)
    // keep the previous cap24 rule so sampling cost stays
    // negligible. The presorted scan above already returned
    // identity for fully sorted inputs."""
new4 = """    // Radix when lmax <= 20 (wins or neutral even shuffled), or
    // orderedness >= 0.88 with (lag-cpl >= lmax - 4, or sampled
    // mean run length at least 2*lmax/3). The meanrun branch
    // (muse 58748) replaces ruling A's direct-radix branches:
    // runs16-cp54 and runs32-cp54 sample identical orderedness
    // and lag-cpl yet split merge/radix by run length. A small-pc
    // band (pc*lmax <= 1300000 with lag-cpl >= lmax/2) takes
    // radix before sampling; small inputs (pc < 4096) otherwise
    // keep the cap24 rule. The presorted scan above already
    // returned identity for fully sorted inputs."""
assert s.count(old4) == 1, s.count(old4)
s = s.replace(old4, new4)

open(p, "w").write(s)
print("patched 58748")
