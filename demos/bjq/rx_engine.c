/* ---- Step6 regex engine (muse 53701): bjq-compatible regex family ---- */
#include "uni_tables.c"

/* ============ range sets ============ */
typedef struct { unsigned int (*r)[2]; int n; int cap; } RxSet;

static void rxset_init(RxSet *s) { s->r = NULL; s->n = 0; s->cap = 0; }
static void rxset_free(RxSet *s) { free(s->r); s->r = NULL; s->n = 0; s->cap = 0; }
static void rxset_reserve(RxSet *s, int need) {
    if (need > s->cap) {
        int c = s->cap ? s->cap * 2 : 16;
        while (c < need) c *= 2;
        s->r = realloc(s->r, (size_t)c * sizeof(*s->r));
        s->cap = c;
    }
}
static void rxset_add(RxSet *s, unsigned int lo, unsigned int hi) {
    if (lo > hi) return;
    int i = 0;
    while (i < s->n && s->r[i][1] + 1 < lo) i++;
    int j = i;
    unsigned int nlo = lo, nhi = hi;
    while (j < s->n && s->r[j][0] <= hi + 1) {
        if (s->r[j][0] < nlo) nlo = s->r[j][0];
        if (s->r[j][1] > nhi) nhi = s->r[j][1];
        j++;
    }
    rxset_reserve(s, s->n + 1);
    memmove(&s->r[i + 1], &s->r[j], (size_t)(s->n - j) * sizeof(*s->r));
    s->r[i][0] = nlo; s->r[i][1] = nhi;
    s->n = s->n - (j - i) + 1;
}
static void rxset_from(RxSet *s, const rx_set *src) {
    rxset_init(s);
    rxset_reserve(s, src->n);
    for (int i = 0; i < src->n; i++) { s->r[i][0] = src->ranges[i][0]; s->r[i][1] = src->ranges[i][1]; }
    s->n = src->n;
}
static void rxset_from_ranges(RxSet *s, const unsigned int (*r)[2], int n) {
    rxset_init(s);
    rxset_reserve(s, n);
    for (int i = 0; i < n; i++) { s->r[i][0] = r[i][0]; s->r[i][1] = r[i][1]; }
    s->n = n;
}
static int rxset_contains(const RxSet *s, unsigned int cp) {
    int lo = 0, hi = s->n - 1;
    while (lo <= hi) {
        int mid = (lo + hi) / 2;
        if (cp < s->r[mid][0]) hi = mid - 1;
        else if (cp > s->r[mid][1]) lo = mid + 1;
        else return 1;
    }
    return 0;
}
static int rx_ranges_contains(const unsigned int (*r)[2], int n, unsigned int cp) {
    int lo = 0, hi = n - 1;
    while (lo <= hi) {
        int mid = (lo + hi) / 2;
        if (cp < r[mid][0]) hi = mid - 1;
        else if (cp > r[mid][1]) lo = mid + 1;
        else return 1;
    }
    return 0;
}
static void rxset_union_into(RxSet *dst, const RxSet *src) {
    for (int i = 0; i < src->n; i++) rxset_add(dst, src->r[i][0], src->r[i][1]);
}
static void rxset_intersect(RxSet *a, const RxSet *b) {
    RxSet out; rxset_init(&out);
    int i = 0, j = 0;
    while (i < a->n && j < b->n) {
        unsigned int lo = a->r[i][0] > b->r[j][0] ? a->r[i][0] : b->r[j][0];
        unsigned int hi = a->r[i][1] < b->r[j][1] ? a->r[i][1] : b->r[j][1];
        if (lo <= hi) rxset_add(&out, lo, hi);
        if (a->r[i][1] < b->r[j][1]) i++; else j++;
    }
    rxset_free(a); *a = out;
}
static void rxset_complement(RxSet *a) {
    RxSet out; rxset_init(&out);
    unsigned int nxt = 0;
    for (int i = 0; i < a->n; i++) {
        if (a->r[i][0] > nxt) rxset_add(&out, nxt, a->r[i][0] - 1);
        nxt = a->r[i][1] + 1;
        if (nxt > 0x10FFFF) break;
    }
    if (nxt <= 0x10FFFF) rxset_add(&out, nxt, 0x10FFFF);
    rxset_free(a); *a = out;
}
static unsigned int rx_fold_cp(unsigned int cp) {
    int lo = 0, hi = rx_fold_n - 1;
    while (lo <= hi) {
        int mid = (lo + hi) / 2;
        if (cp < rx_fold_src[mid]) hi = mid - 1;
        else if (cp > rx_fold_src[mid]) lo = mid + 1;
        else return rx_fold_dst[mid];
    }
    return cp;
}
static void rxset_fold_closure(RxSet *s) {
    RxSet add; rxset_init(&add);
    int i = 0;
    while (i < rx_fold_n) {
        int j = i;
        unsigned int dst = rx_foldb_dst[i];
        while (j < rx_fold_n && rx_foldb_dst[j] == dst) j++;
        int hit = rxset_contains(s, dst);
        if (!hit) {
            for (int k = i; k < j; k++) if (rxset_contains(s, rx_foldb_src[k])) { hit = 1; break; }
        }
        if (hit) {
            rxset_add(&add, dst, dst);
            for (int k = i; k < j; k++) rxset_add(&add, rx_foldb_src[k], rx_foldb_src[k]);
        }
        i = j;
    }
    rxset_union_into(s, &add);
    rxset_free(&add);
}

/* ============ UTF-8 decode (maximal subpart, lossy) ============ */
static int rx_utf8_decode(const unsigned char *s, unsigned long len, unsigned int *cp) {
    unsigned char c = s[0];
    if (c < 0x80) { *cp = c; return 1; }
    int need; unsigned int val; unsigned int minv;
    if (c >= 0xC2 && c <= 0xDF) { need = 2; val = c & 0x1F; minv = 0x80; }
    else if (c >= 0xE0 && c <= 0xEF) { need = 3; val = c & 0x0F; minv = 0x800; }
    else if (c >= 0xF0 && c <= 0xF4) { need = 4; val = c & 0x07; minv = 0x10000; }
    else { *cp = 0xFFFD; return 1; }
    int got = 1;
    for (int i = 1; i < need; i++) {
        if ((unsigned long)i >= len) { *cp = 0xFFFD; return got; }
        unsigned char cc = s[i];
        if (cc < 0x80 || cc > 0xBF) { *cp = 0xFFFD; return got; }
        if (i == 1) {
            if (c == 0xE0 && cc < 0xA0) { *cp = 0xFFFD; return 1; }
            if (c == 0xED && cc > 0x9F) { *cp = 0xFFFD; return 1; }
            if (c == 0xF0 && cc < 0x90) { *cp = 0xFFFD; return 1; }
            if (c == 0xF4 && cc > 0x8F) { *cp = 0xFFFD; return 1; }
        }
        val = (val << 6) | (cc & 0x3F);
        got++;
    }
    if (val < minv || val > 0x10FFFF || (val >= 0xD800 && val <= 0xDFFF)) { *cp = 0xFFFD; return got; }
    *cp = val;
    return need;
}

/* ============ Unicode property lookup ============ */
static int rx_name_lookup(const rx_name *tab, int n, const char *name) {
    int lo = 0, hi = n - 1;
    while (lo <= hi) {
        int mid = (lo + hi) / 2;
        int c = strcmp(name, tab[mid].name);
        if (c < 0) hi = mid - 1;
        else if (c > 0) lo = mid + 1;
        else return tab[mid].id;
    }
    return -1;
}
static void rx_norm_name(const char *src, int len, char *dst) {
    int o = 0;
    for (int i = 0; i < len; i++) {
        unsigned char c = (unsigned char)src[i];
        if (c == ' ' || c == '\t' || c == '\n' || c == '\r' || c == '-' || c == '_') continue;
        if (c >= 'A' && c <= 'Z') c = (unsigned char)(c + 32);
        dst[o++] = (char)c;
    }
    dst[o] = 0;
}
static void rx_set_by_id(RxSet *out, int id) {
    if (id < 37) rxset_from(out, &rx_cats[id]);
    else if (id < 2000) rxset_from(out, &rx_scripts[id - 1000]);
    else if (id < 3000) rxset_from(out, &rx_scxs[id - 2000]);
    else rxset_from(out, &rx_binprops[id - 3000]);
}
/* Resolve a braced \p{...} name. Returns 1 on success (out set, *negate set), 0 unknown. */
static int rx_prop_lookup(const char *raw, int rawlen, int *negate, RxSet *out) {
    char buf[512];
    if (rawlen > 500) return 0;
    *negate = 0;
    int eq = -1;
    for (int i = 0; i < rawlen; i++) if (raw[i] == '=') { eq = i; break; }
    if (eq >= 0) {
        char key[128], val[384];
        rx_norm_name(raw, eq, key);
        rx_norm_name(raw + eq + 1, rawlen - eq - 1, val);
        if (val[0] == '^') return 0;
        if (strcmp(key, "gc") == 0 || strcmp(key, "generalcategory") == 0) {
            int id = rx_name_lookup(rx_gc_names, rx_gc_names_n, val);
            if (id < 0) return 0;
            rxset_from(out, &rx_cats[id]);
            return 1;
        }
        if (strcmp(key, "sc") == 0 || strcmp(key, "script") == 0) {
            int id = rx_name_lookup(rx_sc_names, rx_sc_names_n, val);
            if (id < 0) return 0;
            rxset_from(out, &rx_scripts[id]);
            return 1;
        }
        if (strcmp(key, "scx") == 0 || strcmp(key, "scriptextensions") == 0) {
            int id = rx_name_lookup(rx_sc_names, rx_sc_names_n, val);
            if (id < 0) return 0;
            rxset_from(out, &rx_scxs[id]);
            return 1;
        }
        if (strcmp(key, "age") == 0) {
            for (int i = 0; i < rx_age_versions_n; i++) {
                if (strcmp(val, rx_age_versions[i]) == 0) {
                    rxset_from(out, &rx_ages[i]);
                    return 1;
                }
            }
            return 0;
        }
        return 0;
    }
    rx_norm_name(raw, rawlen, buf);
    char *name = buf;
    if (name[0] == '^') { *negate = 1; name++; }
    if (name[0] == 'i' && name[1] == 's' && name[2] != 0) {
        char *rest = name + 2;
        if (rest[0] == '^') return 0;
        int id = rx_name_lookup(rx_names, rx_names_n, rest);
        if (id < 0) return 0;
        if (id == 27) { rxset_init(out); return 1; } /* IsCs: empty set */
        rx_set_by_id(out, id);
        return 1;
    }
    int id = rx_name_lookup(rx_names, rx_names_n, name);
    if (id < 0) return 0;
    if (id == 27) { rxset_init(out); return 1; } /* Cs: valid, empty over scalars */
    rx_set_by_id(out, id);
    return 1;
}

/* ============ AST ============ */
enum { RXN_EMPTY, RXN_CHAR, RXN_CLASS, RXN_DOT, RXN_ASSERT, RXN_NEGLOOK, RXN_CONCAT, RXN_ALT, RXN_REPEAT, RXN_GROUP };
enum { RXA_BOL, RXA_EOL, RXA_BOS, RXA_EOS, RXA_EOSNL, RXA_WB, RXA_NWB, RXA_WSTART, RXA_WEND };
typedef struct {
    int kind;
    unsigned int cp;   /* CHAR */
    int cls;           /* CLASS pool index */
    int aux;           /* CHAR: fold; DOT: dotall; ASSERT: kind; GROUP: gidx (-1 noncapture) */
    int aux2;          /* ASSERT: multiline; GROUP: flags snapshot inside */
    int child;         /* first child or -1 */
    int next;          /* next sibling or -1 */
    int m, n;          /* REPEAT: n=-1 infinity */
    int greedy, possessive;
    int nl_kind;       /* NEGLOOK atom: 0 char 1 class 2 dot 3 eol 4 eosnl */
    unsigned int nl_cp;
    int nl_cls;
    int nl_fold;
    int nl_dotall;
} RxNode;

static RxNode *rx_nodes = NULL;
static int rx_nnodes = 0, rx_capnodes = 0;
static RxSet **rx_classes = NULL;
static int rx_nclasses = 0, rx_capclasses = 0;

static int rx_node_new(int kind) {
    if (rx_nnodes >= rx_capnodes) {
        rx_capnodes = rx_capnodes ? rx_capnodes * 2 : 256;
        rx_nodes = realloc(rx_nodes, (size_t)rx_capnodes * sizeof(RxNode));
    }
    int idx = rx_nnodes++;
    RxNode *nd = &rx_nodes[idx];
    memset(nd, 0, sizeof(*nd));
    nd->kind = kind;
    nd->child = -1;
    nd->next = -1;
    nd->aux = 0;
    return idx;
}
static int rx_class_add(RxSet *s) {
    if (rx_nclasses >= rx_capclasses) {
        rx_capclasses = rx_capclasses ? rx_capclasses * 2 : 64;
        rx_classes = realloc(rx_classes, (size_t)rx_capclasses * sizeof(RxSet *));
    }
    RxSet *cp = malloc(sizeof(RxSet));
    *cp = *s;
    rx_classes[rx_nclasses] = cp;
    return rx_nclasses++;
}

/* ============ parser ============ */
typedef struct { int i, m, s, x, U; } RxFlags;
static unsigned int *rx_pcps = NULL;
static long *rx_pboff = NULL;
static const unsigned char *rx_effbuf = NULL;
static int rx_pncp = 0;
static long rx_efflen = 0;
static int rx_ppos = 0;
static RxFlags rx_fl;
static int rx_gdepth = 0, rx_cdepth = 0;
static int rx_ngroups = 0;
static int rx_gname_off[64];
static int rx_gname_len[64];
static char rx_gname_buf[8192];
static int rx_gname_used = 0;
static const char *rx_err_msg = NULL;
static long rx_err_x = 0, rx_err_y = 0;
static int rx_err_is_flag = 0;
static char rx_flag_err_text[64];

static int rx_fail(const char *msg, long x, long y) {
    rx_err_msg = msg; rx_err_x = x; rx_err_y = y; rx_err_is_flag = 0;
    return -1;
}
static long rx_boff(int cpidx) { return rx_pboff[cpidx]; }
static int rx_peek(void) { return rx_ppos < rx_pncp ? (int)rx_pcps[rx_ppos] : -1; }
static int rx_peek_at(int off) { return rx_ppos + off < rx_pncp ? (int)rx_pcps[rx_ppos + off] : -1; }
static int rx_is_ws_cp(int cp) { return cp == 32 || cp == 9 || cp == 10 || cp == 11 || cp == 12 || cp == 13; }
static void rx_xskip(void) {
    if (!rx_fl.x) return;
    for (;;) {
        int cp = rx_peek();
        if (cp >= 0 && rx_is_ws_cp(cp)) { rx_ppos++; continue; }
        if (cp == '#') {
            while (rx_ppos < rx_pncp && rx_pcps[rx_ppos] != 10) rx_ppos++;
            continue;
        }
        break;
    }
}
static int rx_flags_pack(RxFlags f) { return f.i | (f.m << 1) | (f.s << 2) | (f.x << 3) | (f.U << 4); }

/* forward */
static int rx_parse_alt(void);
static int rx_parse_class(void);
static int rx_parse_escape(int in_class, int *out_is_set, unsigned int *out_cp, RxSet *out_set);

static int rx_link_children(int kind, int *kids, int nk) {
    if (nk == 0) return rx_node_new(RXN_EMPTY);
    if (nk == 1) return kids[0];
    int nd = rx_node_new(kind);
    rx_nodes[nd].child = kids[0];
    for (int i = 0; i < nk; i++) rx_nodes[kids[i]].next = (i + 1 < nk) ? kids[i + 1] : -1;
    return nd;
}

static int rx_parse_hex(int esc_byte, int kindch, unsigned int *out_cp) {
    /* kindch: 'x' 'u' 'U'; rx_ppos is just after the letter */
    if ((kindch == 'x' || kindch == 'u') && rx_peek() == '{') {
        rx_ppos++;
        long ds = rx_boff(rx_ppos);
        long val = 0;
        int digits = 0;
        for (;;) {
            int cp = rx_peek();
            if (cp < 0) return rx_fail("braced hex escape needs one or more hexadecimal digits", ds, rx_efflen);
            int d = -1;
            if (cp >= '0' && cp <= '9') d = cp - '0';
            else if (cp >= 'a' && cp <= 'f') d = cp - 'a' + 10;
            else if (cp >= 'A' && cp <= 'F') d = cp - 'A' + 10;
            if (d >= 0) {
                val = val * 16 + d;
                if (val > 0x200000) val = 0x200000;
                digits++;
                rx_ppos++;
                continue;
            }
            if (cp == '}') {
                if (digits == 0) return rx_fail("braced hex escape needs one or more hexadecimal digits", ds, rx_boff(rx_ppos + 1));
                long close_end = rx_boff(rx_ppos + 1);
                rx_ppos++;
                if (val >= 0xD800 && val <= 0xDFFF) return rx_fail("hex escape names a UTF-16 surrogate", ds, close_end);
                if (val > 0x10FFFF) return rx_fail("hex escape names a scalar past U+10FFFF", ds, close_end);
                *out_cp = (unsigned int)val;
                return 0;
            }
            return rx_fail("braced hex escape needs one or more hexadecimal digits", ds, rx_boff(rx_ppos + 1));
        }
    }
    int need = kindch == 'x' ? 2 : (kindch == 'u' ? 4 : 8);
    long ds = rx_boff(rx_ppos);
    int avail = rx_pncp - rx_ppos;
    int k = avail < need ? avail : need;
    if (k < need) {
        long end = rx_boff(rx_ppos + k);
        return rx_fail("hex escape needs more hexadecimal digits", ds, end);
    }
    long val = 0;
    for (int i = 0; i < need; i++) {
        int cp = (int)rx_pcps[rx_ppos + i];
        int d = -1;
        if (cp >= '0' && cp <= '9') d = cp - '0';
        else if (cp >= 'a' && cp <= 'f') d = cp - 'a' + 10;
        else if (cp >= 'A' && cp <= 'F') d = cp - 'A' + 10;
        if (d < 0) return rx_fail("hex escape contains a non-hex character", ds, rx_boff(rx_ppos + need));
        val = val * 16 + d;
    }
    long end = rx_boff(rx_ppos + need);
    rx_ppos += need;
    if (val >= 0xD800 && val <= 0xDFFF) return rx_fail("hex escape names a UTF-16 surrogate", ds, end);
    if (val > 0x10FFFF) return rx_fail("hex escape names a scalar past U+10FFFF", ds, end);
    (void)esc_byte;
    *out_cp = (unsigned int)val;
    return 0;
}

/* Parse an escape after the backslash. Returns 0 ok, -1 error.
   out_is_set=1: out_set filled; else out_cp scalar (or assert kind in *out_cp with *out_is_set=2). */
static int rx_parse_escape(int in_class, int *out_is_set, unsigned int *out_cp, RxSet *out_set) {
    long esc = rx_boff(rx_ppos - 1);
    int cp = rx_peek();
    if (cp < 0) return rx_fail("an unknown escape", esc, rx_efflen);
    long cpend = rx_boff(rx_ppos + 1);
    *out_is_set = 0;
    switch (cp) {
    case 'd': case 'D': case 's': case 'S': case 'w': case 'W': {
        rx_ppos++;
        if (cp == 'd' || cp == 'D') rxset_from(out_set, &rx_cats[8]);
        else if (cp == 's' || cp == 'S') rxset_from_ranges(out_set, rx_ws, rx_ws_n);
        else rxset_from_ranges(out_set, rx_word, rx_word_n);
        if (rx_fl.i) rxset_fold_closure(out_set);
        if (cp == 'D' || cp == 'S' || cp == 'W') rxset_complement(out_set);
        *out_is_set = 1;
        return 0;
    }
    case 'p': case 'P': {
        int big = (cp == 'P');
        rx_ppos++;
        int ncp = rx_peek();
        RxSet set;
        int negate = 0;
        if (ncp == '{') {
            rx_ppos++;
            int name_start = rx_ppos;
            while (rx_ppos < rx_pncp && rx_pcps[rx_ppos] != '}') rx_ppos++;
            if (rx_ppos >= rx_pncp) return rx_fail("a property needs `}`", esc, rx_efflen);
            long nbs = rx_boff(name_start), nbe = rx_boff(rx_ppos);
            if (!rx_prop_lookup((const char *)rx_effbuf + nbs, (int)(nbe - nbs), &negate, &set)) {
                return rx_fail("no Unicode property or script is called that", esc, rx_boff(rx_ppos + 1));
            }
            rx_ppos++;
        } else if (ncp >= 'A' && ncp <= 'Z' || ncp >= 'a' && ncp <= 'z') {
            int idx = -1;
            if (ncp == 'L') idx = 30; else if (ncp == 'M') idx = 31; else if (ncp == 'N') idx = 32;
            else if (ncp == 'P') idx = 33; else if (ncp == 'S') idx = 34; else if (ncp == 'Z') idx = 35;
            else if (ncp == 'C') idx = 36;
            if (idx < 0) return rx_fail("no Unicode property or script is called that", esc, cpend);
            rx_ppos++;
            rxset_from(&set, &rx_cats[idx]);
        } else {
            return rx_fail("a property is a single letter or `{name}`", esc, esc + 2);
        }
        if (rx_fl.i) rxset_fold_closure(&set);
        if (big ^ negate) rxset_complement(&set);
        *out_set = set;
        *out_is_set = 1;
        return 0;
    }
    case 'b': case 'B': case 'A': case 'z': case 'Z': case '<': case '>': {
        if (in_class) return rx_fail("this escape is refused; only classes, `$` and `(?!X)` are read", esc, cpend);
        rx_ppos++;
        *out_is_set = 2;
        *out_cp = cp == 'b' ? RXA_WB : cp == 'B' ? RXA_NWB : cp == 'A' ? RXA_BOS : cp == 'z' ? RXA_EOS : cp == 'Z' ? RXA_EOSNL : cp == '<' ? RXA_WSTART : RXA_WEND;
        return 0;
    }
    case 'y': case 'Y':
        return rx_fail("this escape is refused; only classes, `$` and `(?!X)` are read", esc, cpend);
    case 'a': rx_ppos++; *out_cp = 7; return 0;
    case 'f': rx_ppos++; *out_cp = 12; return 0;
    case 'n': rx_ppos++; *out_cp = 10; return 0;
    case 'r': rx_ppos++; *out_cp = 13; return 0;
    case 't': rx_ppos++; *out_cp = 9; return 0;
    case 'v': rx_ppos++; *out_cp = 11; return 0;
    case '0': rx_ppos++; *out_cp = 0; return 0;
    case 'x': case 'u': case 'U': {
        rx_ppos++;
        return rx_parse_hex((int)esc, cp, out_cp);
    }
    default:
        if (cp < 128 && !((cp >= '0' && cp <= '9') || (cp >= 'A' && cp <= 'Z') || (cp >= 'a' && cp <= 'z'))) {
            rx_ppos++;
            *out_cp = (unsigned int)cp;
            return 0;
        }
        return rx_fail("an unknown escape", esc, cpend);
    }
}

/* ============ character class parser ============ */
static const char *rx_posix_names[] = { "alnum", "alpha", "ascii", "blank", "cntrl", "digit", "graph", "lower", "print", "punct", "space", "upper", "word", "xdigit" };
static void rx_posix_set(int idx, RxSet *out) {
    rxset_init(out);
    switch (idx) {
    case 0: rxset_add(out, 0x30, 0x39); rxset_add(out, 0x41, 0x5A); rxset_add(out, 0x61, 0x7A); break;
    case 1: rxset_add(out, 0x41, 0x5A); rxset_add(out, 0x61, 0x7A); break;
    case 2: rxset_add(out, 0, 0x7F); break;
    case 3: rxset_add(out, 9, 9); rxset_add(out, 0x20, 0x20); break;
    case 4: rxset_add(out, 0, 0x1F); rxset_add(out, 0x7F, 0x7F); break;
    case 5: rxset_add(out, 0x30, 0x39); break;
    case 6: rxset_add(out, 0x21, 0x7E); break;
    case 7: rxset_add(out, 0x61, 0x7A); break;
    case 8: rxset_add(out, 0x20, 0x7E); break;
    case 9: rxset_add(out, 0x21, 0x2F); rxset_add(out, 0x3A, 0x40); rxset_add(out, 0x5B, 0x5E); rxset_add(out, 0x5F, 0x5F); rxset_add(out, 0x60, 0x60); rxset_add(out, 0x7B, 0x7E); break;
    case 10: rxset_add(out, 9, 0x0D); rxset_add(out, 0x20, 0x20); break;
    case 11: rxset_add(out, 0x41, 0x5A); break;
    case 12: rxset_add(out, 0x30, 0x39); rxset_add(out, 0x41, 0x5A); rxset_add(out, 0x5F, 0x5F); rxset_add(out, 0x61, 0x7A); break;
    default: rxset_add(out, 0x30, 0x39); rxset_add(out, 0x41, 0x46); rxset_add(out, 0x61, 0x66); break;
    }
}

/* class item kinds */
enum { RXI_SCALAR, RXI_SET, RXI_END, RXI_ANDSEP };
typedef struct { int kind; unsigned int cp; RxSet set; long end_byte; } RxItem;

static int rx_class_item(RxItem *it, int first_item, long cstart);

/* Try POSIX at rx_ppos (peek=='[' and peek_at(1)==':'). Returns 1 if POSIX consumed,
   0 if not POSIX (caller falls back to nested class), -1 error. */
static int rx_try_posix(RxItem *it) {
    long inner = rx_boff(rx_ppos);
    int p = rx_ppos + 2;
    int neg = 0;
    if (p < rx_pncp && rx_pcps[p] == '^') { neg = 1; p++; }
    int name_start = p;
    while (p < rx_pncp && rx_pcps[p] != ':' && rx_pcps[p] != ']') p++;
    if (p >= rx_pncp || rx_pcps[p] != ':') return 0;
    if (p + 1 >= rx_pncp || rx_pcps[p + 1] != ']') return 0;
    long nbs = rx_boff(name_start), nbe = rx_boff(p);
    int nlen = (int)(nbe - nbs);
    int idx = -1;
    for (int i = 0; i < 14; i++) {
        if ((int)strlen(rx_posix_names[i]) == nlen && memcmp(rx_effbuf + nbs, rx_posix_names[i], (size_t)nlen) == 0) { idx = i; break; }
    }
    if (idx < 0) return rx_fail("unknown POSIX character class", inner, rx_boff(p + 2));
    rx_posix_set(idx, &it->set);
    if (neg) rxset_complement(&it->set);
    it->kind = RXI_SET;
    it->end_byte = rx_boff(p + 2);
    rx_ppos = p + 2;
    return 1;
}

static int rx_class_item(RxItem *it, int first_item, long cstart) {
    int cp = rx_peek();
    it->kind = RXI_SCALAR;
    it->cp = 0;
    rxset_init(&it->set);
    if (cp < 0) return rx_fail("an unclosed character class", cstart, rx_efflen);
    if (cp == ']' && !first_item) {
        rx_ppos++;
        it->kind = RXI_END;
        it->end_byte = rx_boff(rx_ppos);
        return 0;
    }
    if (cp == '&' && rx_peek_at(1) == '&') {
        rx_ppos += 2;
        it->kind = RXI_ANDSEP;
        it->end_byte = rx_boff(rx_ppos);
        return 0;
    }
    if (cp == '[') {
        if (rx_peek_at(1) == ':') {
            int r = rx_try_posix(it);
            if (r < 0) return -1;
            if (r == 1) return 0;
        }
        int sub = rx_parse_class();
        if (sub < 0) return -1;
        it->kind = RXI_SET;
        it->set = *rx_classes[rx_nodes[sub].cls];
        /* shallow copy shares ranges; duplicate them */
        RxSet cp2; rxset_init(&cp2);
        rxset_reserve(&cp2, it->set.n);
        for (int i = 0; i < it->set.n; i++) { cp2.r[i][0] = it->set.r[i][0]; cp2.r[i][1] = it->set.r[i][1]; }
        cp2.n = it->set.n;
        it->set = cp2;
        it->end_byte = rx_boff(rx_ppos);
        return 0;
    }
    if (cp == '\\') {
        rx_ppos++;
        int is_set = 0;
        unsigned int scp = 0;
        RxSet set;
        if (rx_parse_escape(1, &is_set, &scp, &set) < 0) return -1;
        if (is_set == 1) {
            it->kind = RXI_SET;
            it->set = set;
        } else {
            it->kind = RXI_SCALAR;
            it->cp = scp;
        }
        it->end_byte = rx_boff(rx_ppos);
        return 0;
    }
    rx_ppos++;
    it->kind = RXI_SCALAR;
    it->cp = (unsigned int)cp;
    it->end_byte = rx_boff(rx_ppos);
    return 0;
}

static int rx_parse_class(void) {
    long cstart = rx_boff(rx_ppos);
    if (rx_cdepth + 1 > 32) return rx_fail("character classes nest too deep", cstart, cstart + 1);
    rx_cdepth++;
    rx_ppos++; /* '[' */
    int neg = 0;
    if (rx_peek() == '^') { neg = 1; rx_ppos++; }
    RxSet result;
    rxset_init(&result);
    int have_operand = 0;
    int first_item = 1;
    for (;;) {
        RxSet operand;
        rxset_init(&operand);
        int operand_first = first_item;
        for (;;) {
            RxItem it;
            if (rx_class_item(&it, operand_first, cstart) < 0) { rxset_free(&operand); rxset_free(&result); rx_cdepth--; return -1; }
            operand_first = 0;
            first_item = 0;
            if (it.kind == RXI_END) {
                if (!have_operand) { result = operand; }
                else { rxset_intersect(&result, &operand); rxset_free(&operand); }
                goto class_done;
            }
            if (it.kind == RXI_ANDSEP) {
                if (!have_operand) { result = operand; have_operand = 1; }
                else { rxset_intersect(&result, &operand); rxset_free(&operand); }
                break;
            }
            if (it.kind == RXI_SET) {
                rxset_union_into(&operand, &it.set);
                rxset_free(&it.set);
                continue;
            }
            /* scalar: check range */
            if (rx_peek() == '-') {
                int after = rx_peek_at(1);
                int is_and = (after == '&' && rx_peek_at(2) == '&');
                if (after >= 0 && after != ']' && !is_and) {
                    long dash = rx_boff(rx_ppos);
                    rx_ppos++;
                    RxItem rit;
                    if (rx_class_item(&rit, 0, cstart) < 0) { rxset_free(&operand); rxset_free(&result); rx_cdepth--; return -1; }
                    if (rit.kind != RXI_SCALAR) {
                        rxset_free(&rit.set);
                        rxset_free(&operand); rxset_free(&result); rx_cdepth--;
                        return rx_fail("a class range needs one scalar on each side, in order", dash, rit.end_byte);
                    }
                    if (it.cp > rit.cp) {
                        rxset_free(&operand); rxset_free(&result); rx_cdepth--;
                        return rx_fail("a class range needs one scalar on each side, in order", dash, rit.end_byte);
                    }
                    rxset_add(&operand, it.cp, rit.cp);
                    continue;
                }
            }
            rxset_add(&operand, it.cp, it.cp);
        }
    }
class_done:
    rx_cdepth--;
    if (rx_fl.i) rxset_fold_closure(&result);
    if (neg) rxset_complement(&result);
    int nd = rx_node_new(RXN_CLASS);
    rx_nodes[nd].cls = rx_class_add(&result);
    return nd;
}

/* ============ atoms, groups, quantifiers ============ */
static int rx_unwrap_single(int node, int *out_node);
static int rx_atom_classify(int node, int *nl_kind, unsigned int *nl_cp, int *nl_cls, int *nl_fold, int *nl_dotall);

static int rx_unwrap_single(int node, int *out_node) {
    int cur = node;
    for (;;) {
        RxNode *nd = &rx_nodes[cur];
        if (nd->kind == RXN_GROUP && nd->aux == -1) {
            if (nd->child < 0) return 0;
            cur = nd->child;
            continue;
        }
        if (nd->kind == RXN_CONCAT) {
            int cnt = 0, single = -1;
            for (int c = nd->child; c >= 0; c = rx_nodes[c].next) {
                if (rx_nodes[c].kind == RXN_EMPTY) continue;
                cnt++; single = c;
                if (cnt > 1) return 0;
            }
            if (cnt != 1) return 0;
            cur = single;
            continue;
        }
        break;
    }
    *out_node = cur;
    return 1;
}
static int rx_atom_classify(int node, int *nl_kind, unsigned int *nl_cp, int *nl_cls, int *nl_fold, int *nl_dotall) {
    int u;
    if (!rx_unwrap_single(node, &u)) return 0;
    RxNode *nd = &rx_nodes[u];
    *nl_fold = 0; *nl_dotall = 0; *nl_cp = 0; *nl_cls = -1;
    switch (nd->kind) {
    case RXN_CHAR: *nl_kind = 0; *nl_cp = nd->cp; *nl_fold = nd->aux; return 1;
    case RXN_CLASS: *nl_kind = 1; *nl_cls = nd->cls; return 1;
    case RXN_DOT: *nl_kind = 2; *nl_dotall = nd->aux; return 1;
    case RXN_ASSERT:
        if (nd->aux == RXA_EOL && nd->aux2 == 0) { *nl_kind = 3; return 1; }
        if (nd->aux == RXA_EOSNL) { *nl_kind = 4; return 1; }
        return 0;
    default: return 0;
    }
}

static int rx_flag_letter(int cp) {
    return cp == 'i' || cp == 'm' || cp == 's' || cp == 'u' || cp == 'x' || cp == 'U';
}
static void rx_apply_flag(RxFlags *f, int cp, int val) {
    switch (cp) {
    case 'i': f->i = val; break;
    case 'm': f->m = val; break;
    case 's': f->s = val; break;
    case 'x': f->x = val; break;
    case 'U': f->U = val; break;
    default: break; /* u: no-op */
    }
}

static int rx_parse_group_named_tail(long gstart);
static int rx_parse_group(void) {
    long gstart = rx_boff(rx_ppos);
    rx_ppos++; /* '(' */
    if (rx_peek() != '?') {
        if (rx_gdepth + 1 > 31) return rx_fail("groups nest too deep", gstart, gstart + 1);
        if (rx_ngroups >= 64) return rx_fail("a pattern may name at most 64 capture groups", gstart, gstart + 1);
        int gidx = ++rx_ngroups;
        rx_gname_off[gidx - 1] = -1;
        RxFlags gsave = rx_fl;
        rx_gdepth++;
        int inner = rx_parse_alt();
        rx_gdepth--;
        rx_fl = gsave;
        if (inner < 0) return -1;
        if (rx_peek() != ')') return rx_fail("a group needs `)`", gstart, rx_efflen);
        rx_ppos++;
        int nd = rx_node_new(RXN_GROUP);
        rx_nodes[nd].aux = gidx;
        rx_nodes[nd].child = inner;
        return nd;
    }
    rx_ppos++; /* '?' */
    int c0 = rx_peek();
    if (c0 == ':') {
        if (rx_gdepth + 1 > 31) return rx_fail("groups nest too deep", gstart, gstart + 1);
        rx_ppos++;
        RxFlags gsave = rx_fl;
        rx_gdepth++;
        int inner = rx_parse_alt();
        rx_gdepth--;
        rx_fl = gsave;
        if (inner < 0) return -1;
        if (rx_peek() != ')') return rx_fail("a group needs `)`", gstart, rx_efflen);
        rx_ppos++;
        int nd = rx_node_new(RXN_GROUP);
        rx_nodes[nd].aux = -1;
        rx_nodes[nd].child = inner;
        return nd;
    }
    if (c0 == '!') {
        if (rx_gdepth + 1 > 31) return rx_fail("groups nest too deep", gstart, gstart + 1);
        rx_ppos++;
        rx_gdepth++;
        int inner = rx_parse_alt();
        rx_gdepth--;
        if (inner < 0) return -1;
        if (rx_peek() != ')') return rx_fail("a group needs `)`", gstart, rx_efflen);
        rx_ppos++;
        long gend = rx_boff(rx_ppos);
        int nd = rx_node_new(RXN_NEGLOOK);
        if (!rx_atom_classify(inner, &rx_nodes[nd].nl_kind, &rx_nodes[nd].nl_cp, &rx_nodes[nd].nl_cls, &rx_nodes[nd].nl_fold, &rx_nodes[nd].nl_dotall)) {
            return rx_fail("an assertion may name one class or scalar, no more", gstart, gend);
        }
        return nd;
    }
    if (c0 == '=') {
        return rx_fail("`(?=...)` is refused; only `(?!X)` with one symbol", gstart, rx_boff(rx_ppos + 1));
    }
    if (c0 == '<') {
        int c1 = rx_peek_at(1);
        if (c1 == '=' || c1 == '!') {
            return rx_fail("lookbehind is refused", gstart, rx_boff(rx_ppos + 2));
        }
        if (rx_gdepth + 1 > 31) return rx_fail("groups nest too deep", gstart, gstart + 1);
        rx_ppos++; /* '<' */
        int name_start = rx_ppos;
        while (rx_ppos < rx_pncp && rx_pcps[rx_ppos] != '>') rx_ppos++;
        if (rx_ppos >= rx_pncp) return rx_fail("a capture group name needs `>`", gstart, rx_efflen);
        long nbs = rx_boff(name_start), nbe = rx_boff(rx_ppos);
        rx_ppos++; /* '>' */
        long gend = rx_boff(rx_ppos);
        if (nbe == nbs) return rx_fail("a capture group name may not be empty", gstart, gend);
        int nlen = (int)(nbe - nbs);
        const unsigned char *nm = rx_effbuf + nbs;
        int valid = 1;
        for (int i = 0; i < nlen; i++) {
            unsigned char c = nm[i];
            int okc = (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || c == '_' || (i > 0 && c >= '0' && c <= '9');
            if (!okc) valid = 0;
        }
        if (!valid) return rx_fail("a capture group name must match [A-Za-z_][A-Za-z0-9_]*", nbs, nbe);
        for (int g = 0; g < rx_ngroups; g++) {
            if (rx_gname_off[g] >= 0 && rx_gname_len[g] == nlen && memcmp(rx_gname_buf + rx_gname_off[g], nm, (size_t)nlen) == 0) {
                return rx_fail("duplicate capture group name", nbs, nbe);
            }
        }
        if (rx_ngroups >= 64) return rx_fail("a pattern may name at most 64 capture groups", gstart, gstart + 1);
        int gidx = ++rx_ngroups;
        rx_gname_off[gidx - 1] = rx_gname_used;
        rx_gname_len[gidx - 1] = nlen;
        memcpy(rx_gname_buf + rx_gname_used, nm, (size_t)nlen);
        rx_gname_used += nlen;
        RxFlags gsave = rx_fl;
        rx_gdepth++;
        int inner = rx_parse_alt();
        rx_gdepth--;
        rx_fl = gsave;
        if (inner < 0) return -1;
        if (rx_peek() != ')') return rx_fail("a group needs `)`", gstart, rx_efflen);
        rx_ppos++;
        int nd = rx_node_new(RXN_GROUP);
        rx_nodes[nd].aux = gidx;
        rx_nodes[nd].child = inner;
        return nd;
    }
    if (c0 == 'P') {
        if (rx_peek_at(1) == '<') {
            rx_ppos++; /* 'P', now at '<' */
            return rx_parse_group_named_tail(gstart);
        }
        return rx_fail("only `(?P<name>...)` is supported here", gstart, rx_peek() < 0 ? rx_efflen : rx_boff(rx_ppos + 2));
    }
    if (rx_flag_letter(c0) || c0 == '-') {
        /* flag group */
        RxFlags nf = rx_fl;
        int neg = 0;
        for (;;) {
            int cp = rx_peek();
            if (cp == ')') {
                if (neg == 2) return rx_fail("dangling flag negation `-`", rx_boff(rx_ppos - 1), rx_boff(rx_ppos));
                rx_ppos++;
                rx_fl = nf;
                int dnd = rx_node_new(RXN_EMPTY);
                rx_nodes[dnd].aux = 1;
                return dnd;
            }
            if (cp == ':') {
                if (neg == 2) return rx_fail("dangling flag negation `-`", rx_boff(rx_ppos - 1), rx_boff(rx_ppos));
                if (rx_gdepth + 1 > 31) return rx_fail("groups nest too deep", gstart, gstart + 1);
                rx_ppos++;
                RxFlags saved = rx_fl;
                rx_fl = nf;
                rx_gdepth++;
                int inner = rx_parse_alt();
                rx_gdepth--;
                rx_fl = saved;
                if (inner < 0) return -1;
                if (rx_peek() != ')') return rx_fail("a group needs `)`", gstart, rx_efflen);
                rx_ppos++;
                int nd = rx_node_new(RXN_GROUP);
                rx_nodes[nd].aux = -1;
                rx_nodes[nd].aux2 = rx_flags_pack(nf);
                rx_nodes[nd].child = inner;
                return nd;
            }
            if (cp == '-') {
                if (neg != 0) return rx_fail("flag negation `-` may appear only once", rx_boff(rx_ppos), rx_boff(rx_ppos + 1));
                neg = 1;
                rx_ppos++;
                int nx = rx_peek();
                if (nx == ')' || nx == ':') {
                    return rx_fail("dangling flag negation `-`", rx_boff(rx_ppos - 1), rx_boff(rx_ppos));
                }
                neg = 2;
                continue;
            }
            if (cp < 0) return rx_fail("only `i`, `m`, `s`, `u`, `x` and `U` are flags here", rx_efflen, rx_efflen);
            if (rx_flag_letter(cp)) {
                rx_apply_flag(&nf, cp, neg ? 0 : 1);
                if (neg == 2) neg = 1;
                rx_ppos++;
                continue;
            }
            return rx_fail("only `i`, `m`, `s`, `u`, `x` and `U` are flags here", rx_boff(rx_ppos), rx_boff(rx_ppos + 1));
        }
    }
    long x = gstart;
    long y = c0 < 0 ? rx_efflen : rx_boff(rx_ppos + 1);
    return rx_fail("an unknown group prefix is refused", x, y);
}

static int rx_parse_group_named_tail(long gstart) {
    /* rx_ppos at '<' after (?P */
    if (rx_gdepth + 1 > 31) return rx_fail("groups nest too deep", gstart, gstart + 1);
    rx_ppos++; /* '<' */
    int name_start = rx_ppos;
    while (rx_ppos < rx_pncp && rx_pcps[rx_ppos] != '>') rx_ppos++;
    if (rx_ppos >= rx_pncp) return rx_fail("a capture group name needs `>`", gstart, rx_efflen);
    long nbs = rx_boff(name_start), nbe = rx_boff(rx_ppos);
    rx_ppos++;
    long gend = rx_boff(rx_ppos);
    if (nbe == nbs) return rx_fail("a capture group name may not be empty", gstart, gend);
    int nlen = (int)(nbe - nbs);
    const unsigned char *nm = rx_effbuf + nbs;
    int valid = 1;
    for (int i = 0; i < nlen; i++) {
        unsigned char c = nm[i];
        int okc = (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || c == '_' || (i > 0 && c >= '0' && c <= '9');
        if (!okc) valid = 0;
    }
    if (!valid) return rx_fail("a capture group name must match [A-Za-z_][A-Za-z0-9_]*", nbs, nbe);
    for (int g = 0; g < rx_ngroups; g++) {
        if (rx_gname_off[g] >= 0 && rx_gname_len[g] == nlen && memcmp(rx_gname_buf + rx_gname_off[g], nm, (size_t)nlen) == 0) {
            return rx_fail("duplicate capture group name", nbs, nbe);
        }
    }
    if (rx_ngroups >= 64) return rx_fail("a pattern may name at most 64 capture groups", gstart, gstart + 1);
    int gidx = ++rx_ngroups;
    rx_gname_off[gidx - 1] = rx_gname_used;
    rx_gname_len[gidx - 1] = nlen;
    memcpy(rx_gname_buf + rx_gname_used, nm, (size_t)nlen);
    rx_gname_used += nlen;
    RxFlags gsave = rx_fl;
    rx_gdepth++;
    int inner = rx_parse_alt();
    rx_gdepth--;
    rx_fl = gsave;
    if (inner < 0) return -1;
    if (rx_peek() != ')') return rx_fail("a group needs `)`", gstart, rx_efflen);
    rx_ppos++;
    int nd = rx_node_new(RXN_GROUP);
    rx_nodes[nd].aux = gidx;
    rx_nodes[nd].child = inner;
    return nd;
}

static int rx_parse_brace(int *out_m, int *out_n) {
    long bstart = rx_boff(rx_ppos);
    rx_ppos++; /* '{' */
    rx_xskip();
    int cp = rx_peek();
    if (cp == ',') return rx_fail("a repetition bound needs a number", bstart, rx_boff(rx_ppos + 1));
    if (cp < '0' || cp > '9') {
        long y = cp < 0 ? rx_efflen : rx_boff(rx_ppos);
        return rx_fail("a repetition bound needs `}`", bstart, y);
    }
    long m = 0;
    while (rx_peek() >= '0' && rx_peek() <= '9') { m = m * 10 + (rx_peek() - '0'); if (m > 100000) m = 100000; rx_ppos++; }
    rx_xskip();
    cp = rx_peek();
    long n = -2;
    if (cp == '}') {
        rx_ppos++;
        n = m;
    } else if (cp == ',') {
        rx_ppos++;
        rx_xskip();
        cp = rx_peek();
        if (cp == '}') {
            rx_ppos++;
            n = -1;
        } else if (cp >= '0' && cp <= '9') {
            n = 0;
            while (rx_peek() >= '0' && rx_peek() <= '9') { n = n * 10 + (rx_peek() - '0'); if (n > 100000) n = 100000; rx_ppos++; }
            rx_xskip();
            if (rx_peek() != '}') {
                long y = rx_peek() < 0 ? rx_efflen : rx_boff(rx_ppos);
                return rx_fail("a repetition bound needs `}`", bstart, y);
            }
            rx_ppos++;
        } else {
            long y = cp < 0 ? rx_efflen : rx_boff(rx_ppos);
            return rx_fail("a repetition bound needs `}`", bstart, y);
        }
    } else {
        long y = cp < 0 ? rx_efflen : rx_boff(rx_ppos);
        return rx_fail("a repetition bound needs `}`", bstart, y);
    }
    long bend = rx_boff(rx_ppos);
    if (n >= 0 && m > n) return rx_fail("a repetition bound ends before it starts", bstart, bend);
    if (m > 4096 || (n >= 0 && n - m > 4096)) return rx_fail("a repetition is unrolled and may span at most 1024", bstart, bend);
    *out_m = (int)m;
    *out_n = (int)n;
    return 0;
}

static int rx_parse_atom(void) {
    int cp = rx_peek();
    if (cp < 0) return rx_node_new(RXN_EMPTY);
    if (cp == '(') return rx_parse_group();
    if (cp == '[') return rx_parse_class();
    if (cp == '.') {
        rx_ppos++;
        int nd = rx_node_new(RXN_DOT);
        rx_nodes[nd].aux = rx_fl.s;
        return nd;
    }
    if (cp == '^') {
        rx_ppos++;
        int nd = rx_node_new(RXN_ASSERT);
        rx_nodes[nd].aux = RXA_BOL;
        rx_nodes[nd].aux2 = rx_fl.m;
        return nd;
    }
    if (cp == '$') {
        rx_ppos++;
        int nd = rx_node_new(RXN_ASSERT);
        rx_nodes[nd].aux = RXA_EOL;
        rx_nodes[nd].aux2 = rx_fl.m;
        return nd;
    }
    if (cp == '\\') {
        rx_ppos++;
        int is_set = 0;
        unsigned int scp = 0;
        RxSet set;
        if (rx_parse_escape(0, &is_set, &scp, &set) < 0) return -1;
        if (is_set == 1) {
            int nd = rx_node_new(RXN_CLASS);
            rx_nodes[nd].cls = rx_class_add(&set);
            return nd;
        }
        if (is_set == 2) {
            int nd = rx_node_new(RXN_ASSERT);
            rx_nodes[nd].aux = (int)scp;
            rx_nodes[nd].aux2 = 0;
            return nd;
        }
        int nd = rx_node_new(RXN_CHAR);
        rx_nodes[nd].cp = scp;
        rx_nodes[nd].aux = rx_fl.i;
        return nd;
    }
    rx_ppos++;
    int nd = rx_node_new(RXN_CHAR);
    rx_nodes[nd].cp = (unsigned int)cp;
    rx_nodes[nd].aux = rx_fl.i;
    return nd;
}

static int rx_parse_repeat(void) {
    int atom = rx_parse_atom();
    if (atom < 0) return -1;
    rx_xskip();
    int cp = rx_peek();
    if (rx_nodes[atom].kind == RXN_EMPTY && rx_nodes[atom].aux == 1) {
        if (cp == '{') return rx_fail("a repetition bound has nothing before it to repeat", rx_boff(rx_ppos), rx_boff(rx_ppos + 1));
        if (cp == '*' || cp == '+' || cp == '?') return rx_fail("a repetition has nothing before it to repeat", rx_boff(rx_ppos), rx_boff(rx_ppos + 1));
        return atom;
    }
    int m, n;
    int have = 1;
    if (cp == '*') { rx_ppos++; m = 0; n = -1; }
    else if (cp == '+') { rx_ppos++; m = 1; n = -1; }
    else if (cp == '?') { rx_ppos++; m = 0; n = 1; }
    else if (cp == '{') { if (rx_parse_brace(&m, &n) < 0) return -1; }
    else have = 0;
    if (!have) return atom;
    int greedy = !rx_fl.U;
    int possessive = 0;
    rx_xskip();
    cp = rx_peek();
    if (cp == '?') { rx_ppos++; greedy = !greedy; }
    else if (cp == '+') {
        long pbyte = rx_boff(rx_ppos);
        rx_ppos++;
        int k, cls, fold, da;
        unsigned int acp;
        if (!rx_atom_classify(atom, &k, &acp, &cls, &fold, &da)) {
            return rx_fail("a possessive repeat needs one class or scalar, not a group", pbyte, pbyte + 1);
        }
        possessive = 1;
    }
    rx_xskip();
    cp = rx_peek();
    if (cp == '{') {
        return rx_fail("a repetition bound has nothing before it to repeat", rx_boff(rx_ppos), rx_boff(rx_ppos + 1));
    }
    if (cp == '*' || cp == '+' || cp == '?') {
        return rx_fail("a repetition has nothing before it to repeat", rx_boff(rx_ppos), rx_boff(rx_ppos + 1));
    }
    int nd = rx_node_new(RXN_REPEAT);
    rx_nodes[nd].child = atom;
    rx_nodes[nd].m = m;
    rx_nodes[nd].n = n;
    rx_nodes[nd].greedy = greedy;
    rx_nodes[nd].possessive = possessive;
    return nd;
}

static int rx_parse_concat(void) {
    int kids[4096];
    int nk = 0;
    for (;;) {
        rx_xskip();
        int cp = rx_peek();
        if (cp < 0 || cp == '|' || cp == ')') break;
        if (cp == '*' || cp == '+' || cp == '?') {
            return rx_fail("a repetition has nothing before it to repeat", rx_boff(rx_ppos), rx_boff(rx_ppos + 1));
        }
        if (cp == '{') {
            return rx_fail("a repetition bound has nothing before it to repeat", rx_boff(rx_ppos), rx_boff(rx_ppos + 1));
        }
        int r = rx_parse_repeat();
        if (r < 0) return -1;
        if (nk < 4096) kids[nk++] = r;
        else {
            /* fold into a concat node to bound stack array */
            int nd = rx_link_children(RXN_CONCAT, kids, nk);
            kids[0] = nd; kids[1] = r; nk = 2;
        }
    }
    return rx_link_children(RXN_CONCAT, kids, nk);
}

static int rx_parse_alt(void) {
    int branches[1024];
    int nb = 0;
    int first = rx_parse_concat();
    if (first < 0) return -1;
    branches[nb++] = first;
    while (rx_peek() == '|') {
        rx_ppos++;
        int b = rx_parse_concat();
        if (b < 0) return -1;
        if (nb < 1024) branches[nb++] = b;
        else {
            int nd = rx_link_children(RXN_ALT, branches, nb);
            branches[0] = nd; branches[1] = b; nb = 2;
        }
    }
    return rx_link_children(RXN_ALT, branches, nb);
}

/* ============ budgets ============ */
#define RX_BIG 100000000L
static long rx_ast_count(int node) {
    RxNode *nd = &rx_nodes[node];
    long v;
    switch (nd->kind) {
    case RXN_EMPTY: return 0;
    case RXN_CHAR: case RXN_CLASS: case RXN_DOT: case RXN_ASSERT: case RXN_NEGLOOK: return 1;
    case RXN_GROUP: {
        long c = rx_ast_count(nd->child);
        v = c + (nd->aux >= 0 ? 2 : 0);
        break;
    }
    case RXN_CONCAT: {
        v = 0;
        for (int c = nd->child; c >= 0; c = rx_nodes[c].next) { v += rx_ast_count(c); if (v > RX_BIG) return RX_BIG; }
        break;
    }
    case RXN_ALT: {
        v = 0;
        int nb = 0;
        for (int c = nd->child; c >= 0; c = rx_nodes[c].next) { v += rx_ast_count(c); nb++; if (v > RX_BIG) return RX_BIG; }
        v += (nb - 1);
        break;
    }
    case RXN_REPEAT: {
        long sub = rx_ast_count(nd->child);
        if (nd->n >= 0) v = (long)nd->m * sub + (long)(nd->n - nd->m) * (sub + 1);
        else v = (long)nd->m * sub + (sub + 1);
        break;
    }
    default: return 0;
    }
    return v > RX_BIG ? RX_BIG : v;
}
static long rx_nfa_count(int node) {
    RxNode *nd = &rx_nodes[node];
    long v;
    switch (nd->kind) {
    case RXN_EMPTY: return 0;
    case RXN_CHAR: case RXN_CLASS: case RXN_DOT: case RXN_ASSERT: case RXN_NEGLOOK: return 1;
    case RXN_GROUP: return rx_nfa_count(nd->child);
    case RXN_CONCAT: {
        v = 0;
        for (int c = nd->child; c >= 0; c = rx_nodes[c].next) { v += rx_nfa_count(c); if (v > RX_BIG) return RX_BIG; }
        break;
    }
    case RXN_ALT: {
        v = 0;
        int nb = 0;
        for (int c = nd->child; c >= 0; c = rx_nodes[c].next) { v += rx_nfa_count(c); nb++; if (v > RX_BIG) return RX_BIG; }
        v += (nb - 1);
        break;
    }
    case RXN_REPEAT: {
        long sub = rx_nfa_count(nd->child);
        if (nd->possessive) v = 1;
        else if (nd->n >= 0) v = (long)nd->m * sub + (long)(nd->n - nd->m) * (sub + 1);
        else if (nd->m >= 1) v = (long)nd->m * sub + 1;
        else v = sub + 1;
        break;
    }
    default: return 0;
    }
    return v > RX_BIG ? RX_BIG : v;
}

/* ============ instruction generation ============ */
enum { RXI_CHAR, RXI_CLASS, RXI_DOT, RXI_SPLIT, RXI_JMP, RXI_SAVE, RXI_ASSERT, RXI_NEGLOOK, RXI_POSSESS, RXI_MATCH };
typedef struct {
    int op;
    unsigned int cp;
    int cls;
    int fold;
    int dotall;
    int x, y;
    int slot;
    int akind;
    int ml;
    int nl_kind;
    int pmin, pmax;
    /* split metadata for workload */
    int sp_kind;      /* 0 quest 1 star 2 alt */
    int sp_lazy;
    int sp_sub_consumes;
    unsigned int sp_atom_id;
    int sp_mbs;
    int sp_same_atom;
    int sp_splits_before;
    int sp_expansion_first;
    int sp_repeat_m;
    int sp_repeat_copies;
} RxInst;
static RxInst *rx_prog = NULL;
static int rx_nprog = 0, rx_capprog = 0;
static int rx_emit(int op) {
    if (rx_nprog >= rx_capprog) {
        rx_capprog = rx_capprog ? rx_capprog * 2 : 1024;
        rx_prog = realloc(rx_prog, (size_t)rx_capprog * sizeof(RxInst));
    }
    int idx = rx_nprog++;
    memset(&rx_prog[idx], 0, sizeof(RxInst));
    rx_prog[idx].op = op;
    rx_prog[idx].cls = -1;
    rx_prog[idx].x = -1; rx_prog[idx].y = -1;
    return idx;
}
static int rx_node_consumes(int node) {
    RxNode *nd = &rx_nodes[node];
    switch (nd->kind) {
    case RXN_CHAR: case RXN_CLASS: case RXN_DOT: return 1;
    case RXN_GROUP: return rx_node_consumes(nd->child);
    case RXN_CONCAT:
        for (int c = nd->child; c >= 0; c = rx_nodes[c].next) if (rx_node_consumes(c)) return 1;
        return 0;
    case RXN_ALT:
        for (int c = nd->child; c >= 0; c = rx_nodes[c].next) if (rx_node_consumes(c)) return 1;
        return 0;
    case RXN_REPEAT:
        if (nd->n == 0) return 0;
        return rx_node_consumes(nd->child);
    default: return 0;
    }
}
static int rx_node_atom_id(int node, unsigned int *id) {
    RxNode *nd = &rx_nodes[node];
    switch (nd->kind) {
    case RXN_CHAR: *id = nd->cp; return 1;
    case RXN_CLASS: *id = 0x110000u + (unsigned int)nd->cls; return 1;
    case RXN_DOT: *id = 0x220000u; return 1;
    case RXN_GROUP: return rx_node_atom_id(nd->child, id);
    default: return 0;
    }
}
/* mandatory-atom context */
#define RX_MAXIDS 8192
typedef struct { unsigned int ids[RX_MAXIDS]; int cnts[RX_MAXIDS]; int n; int states; } RxMand;
static void rx_mand_add(RxMand *mc, unsigned int id, int cnt) {
    for (int i = 0; i < mc->n; i++) if (mc->ids[i] == id) { mc->cnts[i] += cnt; return; }
    if (mc->n < RX_MAXIDS) { mc->ids[mc->n] = id; mc->cnts[mc->n] = cnt; mc->n++; }
}
static int rx_mand_has(const RxMand *mc, unsigned int id) {
    for (int i = 0; i < mc->n; i++) if (mc->ids[i] == id) return 1;
    return 0;
}
static void rx_mand_node(int node, RxMand *mc);
static void rx_mand_node(int node, RxMand *mc) {
    RxNode *nd = &rx_nodes[node];
    switch (nd->kind) {
    case RXN_CHAR: rx_mand_add(mc, nd->cp, 1); mc->states += 1; break;
    case RXN_CLASS: rx_mand_add(mc, 0x110000u + (unsigned int)nd->cls, 1); mc->states += 1; break;
    case RXN_DOT: rx_mand_add(mc, 0x220000u, 1); mc->states += 1; break;
    case RXN_GROUP: rx_mand_node(nd->child, mc); break;
    case RXN_CONCAT:
        for (int c = nd->child; c >= 0; c = rx_nodes[c].next) rx_mand_node(c, mc);
        break;
    case RXN_ALT: {
        RxMand acc; acc.n = 0; acc.states = -1;
        for (int c = nd->child; c >= 0; c = rx_nodes[c].next) {
            RxMand b; b.n = 0; b.states = 0;
            rx_mand_node(c, &b);
            if (acc.states < 0) { acc = b; continue; }
            int w = 0;
            for (int i = 0; i < acc.n; i++) {
                int found = -1;
                for (int j = 0; j < b.n; j++) if (b.ids[j] == acc.ids[i]) { found = j; break; }
                if (found >= 0) {
                    acc.ids[w] = acc.ids[i];
                    acc.cnts[w] = acc.cnts[i] < b.cnts[found] ? acc.cnts[i] : b.cnts[found];
                    w++;
                }
            }
            acc.n = w;
            acc.states = acc.states < b.states ? acc.states : b.states;
        }
        for (int i = 0; i < acc.n; i++) rx_mand_add(mc, acc.ids[i], acc.cnts[i]);
        mc->states += acc.states > 0 ? acc.states : 0;
        break;
    }
    case RXN_REPEAT: {
        if (nd->m >= 1) {
            RxMand sub; sub.n = 0; sub.states = 0;
            rx_mand_node(nd->child, &sub);
            for (int i = 0; i < sub.n; i++) rx_mand_add(mc, sub.ids[i], sub.cnts[i] * nd->m);
            mc->states += sub.states * nd->m;
        }
        break;
    }
    default: break;
    }
}

typedef struct {
    RxMand mand;
    int splits_before;
    int expansion_first;
    int repeat_m;
    int repeat_copies;
} RxGenCtx;

static void rx_gen(int node, RxGenCtx *ctx);
static void rx_gen_repeat(int node, RxGenCtx *ctx) {
    RxNode *nd = &rx_nodes[node];
    int sub = nd->child;
    int m = nd->m, n = nd->n;
    int copies = n >= 0 ? n : m + 1;
    if (nd->possessive) {
        int k, cls, fold, da;
        unsigned int acp;
        rx_atom_classify(sub, &k, &acp, &cls, &fold, &da);
        int pc = rx_emit(RXI_POSSESS);
        rx_prog[pc].nl_kind = k;
        rx_prog[pc].cp = acp;
        rx_prog[pc].cls = cls;
        rx_prog[pc].fold = fold;
        rx_prog[pc].dotall = da;
        rx_prog[pc].pmin = m;
        rx_prog[pc].pmax = n;
        if (m >= 1) {
            RxMand sm; sm.n = 0; sm.states = 0;
            rx_mand_node(sub, &sm);
            for (int i = 0; i < sm.n; i++) rx_mand_add(&ctx->mand, sm.ids[i], sm.cnts[i] * m);
            ctx->mand.states += sm.states * m;
        }
        return;
    }
    if (n == 0) return;
    int sub_consumes = rx_node_consumes(sub);
    unsigned int atom_id = 0;
    int has_atom = rx_node_atom_id(sub, &atom_id);
    /* mandatory copies (for {m,} with m>=1 the loop body is the m-th copy) */
    int mand_copies = (n < 0 && m >= 1) ? m - 1 : m;
    for (int i = 0; i < mand_copies; i++) {
        RxGenCtx c2 = *ctx;
        if (i == 0) { /* expansion_first stays */ }
        else c2.expansion_first = 0;
        rx_gen(sub, &c2);
        ctx->mand = c2.mand;
        ctx->splits_before = c2.splits_before;
        ctx->expansion_first = 0;
    }
    if (n < 0) {
        if (m == 0) {
            int sp = rx_emit(RXI_SPLIT);
            rx_prog[sp].sp_kind = 1;
            rx_prog[sp].sp_lazy = !nd->greedy;
            rx_prog[sp].sp_sub_consumes = sub_consumes;
            rx_prog[sp].sp_atom_id = atom_id;
            rx_prog[sp].sp_mbs = ctx->mand.states;
            rx_prog[sp].sp_same_atom = has_atom && rx_mand_has(&ctx->mand, atom_id);
            rx_prog[sp].sp_splits_before = ctx->splits_before;
            rx_prog[sp].sp_expansion_first = ctx->expansion_first;
            rx_prog[sp].sp_repeat_m = m;
            rx_prog[sp].sp_repeat_copies = copies;
            ctx->splits_before++;
            int body = rx_nprog;
            RxGenCtx c2 = *ctx;
            c2.expansion_first = 0;
            rx_gen(sub, &c2);
            ctx->splits_before = c2.splits_before;
            int jmp = rx_emit(RXI_JMP);
            rx_prog[jmp].x = sp;
            int after = rx_nprog;
            if (nd->greedy) { rx_prog[sp].x = body; rx_prog[sp].y = after; }
            else { rx_prog[sp].x = after; rx_prog[sp].y = body; }
        } else {
            int body = rx_nprog;
            RxGenCtx c2 = *ctx;
            c2.expansion_first = 0;
            rx_gen(sub, &c2);
            ctx->mand = c2.mand;
            ctx->splits_before = c2.splits_before;
            int sp = rx_emit(RXI_SPLIT);
            rx_prog[sp].sp_kind = 1;
            rx_prog[sp].sp_lazy = !nd->greedy;
            rx_prog[sp].sp_sub_consumes = sub_consumes;
            rx_prog[sp].sp_atom_id = atom_id;
            rx_prog[sp].sp_mbs = ctx->mand.states;
            rx_prog[sp].sp_same_atom = has_atom && rx_mand_has(&ctx->mand, atom_id);
            rx_prog[sp].sp_splits_before = ctx->splits_before;
            rx_prog[sp].sp_expansion_first = 0;
            rx_prog[sp].sp_repeat_m = m;
            rx_prog[sp].sp_repeat_copies = copies;
            ctx->splits_before++;
            int after = rx_nprog;
            if (nd->greedy) { rx_prog[sp].x = body; rx_prog[sp].y = after; }
            else { rx_prog[sp].x = after; rx_prog[sp].y = body; }
        }
        return;
    }
    /* finite optional copies */
    int opt = n - m;
    int splits[8192];
    for (int i = 0; i < opt; i++) {
        int sp = rx_emit(RXI_SPLIT);
        splits[i] = sp;
        rx_prog[sp].sp_kind = 0;
        rx_prog[sp].sp_lazy = !nd->greedy;
        rx_prog[sp].sp_sub_consumes = sub_consumes;
        rx_prog[sp].sp_atom_id = atom_id;
        rx_prog[sp].sp_mbs = ctx->mand.states;
        rx_prog[sp].sp_same_atom = has_atom && rx_mand_has(&ctx->mand, atom_id);
        rx_prog[sp].sp_splits_before = ctx->splits_before;
        rx_prog[sp].sp_expansion_first = ctx->expansion_first && i == 0;
        rx_prog[sp].sp_repeat_m = m;
        rx_prog[sp].sp_repeat_copies = copies;
        ctx->splits_before++;
        int body = rx_nprog;
        RxGenCtx c2 = *ctx;
        c2.expansion_first = 0;
        rx_gen(sub, &c2);
        ctx->splits_before = c2.splits_before;
        rx_prog[sp].x = body;
    }
    int after = rx_nprog;
    for (int i = 0; i < opt; i++) {
        int sp = splits[i];
        if (nd->greedy) { /* x=body, y=after */ rx_prog[sp].y = after; }
        else { int body = rx_prog[sp].x; rx_prog[sp].x = after; rx_prog[sp].y = body; }
    }
    ctx->expansion_first = 0;
}

static void rx_gen(int node, RxGenCtx *ctx) {
    RxNode *nd = &rx_nodes[node];
    switch (nd->kind) {
    case RXN_EMPTY: break;
    case RXN_CHAR: {
        int pc = rx_emit(RXI_CHAR);
        rx_prog[pc].cp = nd->cp;
        rx_prog[pc].fold = nd->aux;
        rx_mand_add(&ctx->mand, nd->cp, 1);
        ctx->mand.states++;
        ctx->expansion_first = 0;
        break;
    }
    case RXN_CLASS: {
        int pc = rx_emit(RXI_CLASS);
        rx_prog[pc].cls = nd->cls;
        rx_mand_add(&ctx->mand, 0x110000u + (unsigned int)nd->cls, 1);
        ctx->mand.states++;
        ctx->expansion_first = 0;
        break;
    }
    case RXN_DOT: {
        int pc = rx_emit(RXI_DOT);
        rx_prog[pc].dotall = nd->aux;
        rx_mand_add(&ctx->mand, 0x220000u, 1);
        ctx->mand.states++;
        ctx->expansion_first = 0;
        break;
    }
    case RXN_ASSERT: {
        int pc = rx_emit(RXI_ASSERT);
        rx_prog[pc].akind = nd->aux;
        rx_prog[pc].ml = nd->aux2;
        ctx->expansion_first = 0;
        break;
    }
    case RXN_NEGLOOK: {
        int pc = rx_emit(RXI_NEGLOOK);
        rx_prog[pc].nl_kind = nd->nl_kind;
        rx_prog[pc].cp = nd->nl_cp;
        rx_prog[pc].cls = nd->nl_cls;
        rx_prog[pc].fold = nd->nl_fold;
        rx_prog[pc].dotall = nd->nl_dotall;
        ctx->expansion_first = 0;
        break;
    }
    case RXN_GROUP: {
        if (nd->aux >= 0) {
            int pc = rx_emit(RXI_SAVE);
            rx_prog[pc].slot = 2 * nd->aux;
        }
        rx_gen(nd->child, ctx);
        if (nd->aux >= 0) {
            int pc = rx_emit(RXI_SAVE);
            rx_prog[pc].slot = 2 * nd->aux + 1;
        }
        break;
    }
    case RXN_CONCAT:
        for (int c = nd->child; c >= 0; c = rx_nodes[c].next) rx_gen(c, ctx);
        break;
    case RXN_ALT: {
        int jmps[1024];
        int nj = 0;
        int branches[1024];
        int nb = 0;
        for (int c = nd->child; c >= 0; c = rx_nodes[c].next) branches[nb++] = c;
        RxMand entry_mand = ctx->mand;
        int entry_sb = ctx->splits_before;
        for (int i = 0; i < nb; i++) {
            int sp = -1;
            if (i < nb - 1) {
                sp = rx_emit(RXI_SPLIT);
                rx_prog[sp].sp_kind = 2;
                rx_prog[sp].sp_lazy = 0;
                rx_prog[sp].sp_sub_consumes = rx_node_consumes(branches[i]);
                rx_prog[sp].sp_mbs = entry_mand.states;
                rx_prog[sp].sp_splits_before = entry_sb;
                rx_prog[sp].sp_expansion_first = ctx->expansion_first && i == 0;
                rx_prog[sp].sp_repeat_m = ctx->repeat_m;
                rx_prog[sp].sp_repeat_copies = ctx->repeat_copies;
                ctx->splits_before++;
            }
            int body = rx_nprog;
            RxGenCtx c2 = *ctx;
            c2.mand = entry_mand;
            c2.splits_before = entry_sb + (i < nb - 1 ? 1 : 0);
            c2.expansion_first = ctx->expansion_first && i == 0;
            rx_gen(branches[i], &c2);
            if (c2.splits_before > ctx->splits_before) ctx->splits_before = c2.splits_before;
            if (i < nb - 1) {
                int jmp = rx_emit(RXI_JMP);
                jmps[nj++] = jmp;
                rx_prog[sp].x = body;
                rx_prog[sp].y = rx_nprog;
            }
        }
        int after = rx_nprog;
        for (int i = 0; i < nj; i++) rx_prog[jmps[i]].x = after;
        RxMand am; am.n = 0; am.states = 0;
        rx_mand_node(node, &am);
        for (int i = 0; i < am.n; i++) rx_mand_add(&ctx->mand, am.ids[i], am.cnts[i]);
        ctx->mand.states += am.states;
        ctx->expansion_first = 0;
        break;
    }
    case RXN_REPEAT:
        rx_gen_repeat(node, ctx);
        break;
    default: break;
    }
}

/* ============ workload (S258 model) ============ */
static int *rx_stamp = NULL;
static int rx_stamp_cur = 0;
static void rx_closure(int start, int end, int *distinct_in, int *char_states, int *reaches_end, unsigned int *idset, int *nidset) {
    /* DFS over [start,end) epsilon edges */
    int stack[16384];
    int sp = 0;
    *distinct_in = 0; *char_states = 0; *reaches_end = 0; *nidset = 0;
    rx_stamp_cur++;
    if (start >= end) { *reaches_end = 1; return; }
    stack[sp++] = start;
    rx_stamp[start] = rx_stamp_cur;
    while (sp > 0) {
        int pc = stack[--sp];
        if (pc >= end) { *reaches_end = 1; continue; }
        RxInst *in = &rx_prog[pc];
        switch (in->op) {
        case RXI_SPLIT:
            if (in->x >= 0 && rx_stamp[in->x] != rx_stamp_cur) { rx_stamp[in->x] = rx_stamp_cur; if (sp < 16384) stack[sp++] = in->x; }
            if (in->y >= 0 && rx_stamp[in->y] != rx_stamp_cur) { rx_stamp[in->y] = rx_stamp_cur; if (sp < 16384) stack[sp++] = in->y; }
            break;
        case RXI_JMP:
            if (in->x >= 0 && rx_stamp[in->x] != rx_stamp_cur) { rx_stamp[in->x] = rx_stamp_cur; if (sp < 16384) stack[sp++] = in->x; }
            break;
        case RXI_SAVE: case RXI_ASSERT:
            if (pc + 1 < end || pc + 1 == end) {
                if (pc + 1 >= end) *reaches_end = 1;
                else if (rx_stamp[pc + 1] != rx_stamp_cur) { rx_stamp[pc + 1] = rx_stamp_cur; if (sp < 16384) stack[sp++] = pc + 1; }
            }
            break;
        case RXI_CHAR: case RXI_CLASS: case RXI_DOT: case RXI_POSSESS: {
            (*char_states)++;
            unsigned int id = in->op == RXI_CHAR ? in->cp : in->op == RXI_CLASS ? 0x110000u + (unsigned int)in->cls : in->op == RXI_DOT ? 0x220000u : (in->nl_kind == 0 ? in->cp : in->nl_kind == 1 ? 0x110000u + (unsigned int)in->cls : in->nl_kind == 2 ? 0x220000u : 0x330000u);
            int found = 0;
            for (int i = 0; i < *nidset; i++) if (idset[i] == id) { found = 1; break; }
            if (!found && *nidset < RX_MAXIDS) idset[(*nidset)++] = id;
            break;
        }
        default: break;
        }
    }
    *distinct_in = *nidset;
}
static long rx_s258(int start, int end) {
    /* distinct ids in fragment */
    static unsigned int frag_ids[RX_MAXIDS];
    static int frag_last[RX_MAXIDS];
    static unsigned int closure_ids[RX_MAXIDS];
    int nids = 0;
    long states = 0;
    for (int pc = start; pc < end; pc++) {
        RxInst *in = &rx_prog[pc];
        if (in->op == RXI_CHAR || in->op == RXI_CLASS || in->op == RXI_DOT || in->op == RXI_SPLIT || in->op == RXI_ASSERT || in->op == RXI_NEGLOOK || in->op == RXI_POSSESS) states++;
        unsigned int id = 0;
        int has = 0;
        if (in->op == RXI_CHAR) { id = in->cp; has = 1; }
        else if (in->op == RXI_CLASS) { id = 0x110000u + (unsigned int)in->cls; has = 1; }
        else if (in->op == RXI_DOT) { id = 0x220000u; has = 1; }
        else if (in->op == RXI_POSSESS) {
            if (in->nl_kind == 0) { id = in->cp; has = 1; }
            else if (in->nl_kind == 1) { id = 0x110000u + (unsigned int)in->cls; has = 1; }
            else if (in->nl_kind == 2) { id = 0x220000u; has = 1; }
            else { id = 0x330000u; has = 1; }
        }
        if (has) {
            int found = -1;
            for (int i = 0; i < nids; i++) if (frag_ids[i] == id) { found = i; break; }
            if (found >= 0) frag_last[found] = pc;
            else if (nids < RX_MAXIDS) { frag_ids[nids] = id; frag_last[nids] = pc; nids++; }
        }
    }
    long wsum = 0;
    for (int pc = start; pc < end; pc++) {
        RxInst *in = &rx_prog[pc];
        if (in->op != RXI_SPLIT) continue;
        if (in->sp_lazy) continue;
        long w = 0;
        int distinct_in = 0, char_states = 0, reaches_end = 0, ncl = 0;
        rx_closure(pc, end, &distinct_in, &char_states, &reaches_end, closure_ids, &ncl);
        int outside = 0;
        for (int i = 0; i < nids; i++) {
            if (frag_last[i] < pc) continue;
            int found = 0;
            for (int j = 0; j < ncl; j++) if (closure_ids[j] == frag_ids[i]) { found = 1; break; }
            if (!found) outside++;
        }
        /* bonus */
        long bonus = 0;
        int bonus_cond = 0;
        if (in->sp_kind == 0 || in->sp_kind == 1) {
            /* atom id in mand-before set distinct from atom itself: use fragment ids before pc */
            for (int q = start; q < pc; q++) {
                RxInst *qi = &rx_prog[q];
                unsigned int qid = 0; int qhas = 0;
                if (qi->op == RXI_CHAR) { qid = qi->cp; qhas = 1; }
                else if (qi->op == RXI_CLASS) { qid = 0x110000u + (unsigned int)qi->cls; qhas = 1; }
                else if (qi->op == RXI_DOT) { qid = 0x220000u; qhas = 1; }
                if (qhas && qid == in->sp_atom_id) { bonus_cond = 1; break; }
            }
        }
        if (in->sp_expansion_first && in->sp_repeat_copies > 1) bonus_cond = 1;
        if (bonus_cond) {
            long b = 72L * (distinct_in - 1) - 36L * (char_states - distinct_in - 1 > 0 ? char_states - distinct_in - 1 : 0);
            bonus = b > 0 ? b : 0;
        }
        if (in->sp_kind == 2) {
            if (reaches_end) w = 250 + 122L * outside;
            else w = 6L * outside - 3;
        } else if (in->sp_kind == 0) {
            if (!in->sp_sub_consumes) w = 0;
            else if (in->sp_same_atom) {
                long base = 306 + 61L * (in->sp_mbs > 1 ? in->sp_mbs - 1 : 0) - 61L * in->sp_mbs * in->sp_splits_before;
                if (base < 0) base = 0;
                w = base + 122L * outside + bonus;
            } else if (in->sp_mbs > 0) w = 0;
            else w = 250 + 122L * outside + bonus;
        } else { /* star */
            if (in->sp_repeat_m == 0) w = 0;
            else if (!in->sp_sub_consumes) w = 0;
            else if (in->sp_same_atom) w = 198L * in->sp_repeat_m + 109 + 122L * outside + bonus;
            else w = 0;
        }
        if (w > 0) wsum += w;
    }
    return wsum + 4 * states;
}
static long rx_workload = 0;
static void rx_work_walk(int node, RxGenCtx *ctx) {
    RxNode *nd = &rx_nodes[node];
    switch (nd->kind) {
    case RXN_REPEAT: {
        int sub = nd->child;
        int m = nd->m, n = nd->n;
        int copies = n >= 0 ? n : m + 1;
        int start = rx_nprog;
        RxGenCtx gctx = *ctx;
        gctx.expansion_first = 1;
        gctx.repeat_m = m;
        gctx.repeat_copies = copies;
        gctx.splits_before = 0;
        rx_gen(sub, &gctx);
        int end = rx_nprog;
        int has_split = 0;
        for (int pc = start; pc < end; pc++) if (rx_prog[pc].op == RXI_SPLIT) { has_split = 1; break; }
        int count_it = 0;
        if (copies > 0 && !(m == 1 && n == 1)) {
            if (n < 0 || n > m || has_split) count_it = 1;
        }
        if (count_it) {
            long s = rx_s258(start, end);
            rx_workload += s * (2L * copies - 1);
        }
        rx_nprog = start;
        rx_work_walk(sub, ctx);
        break;
    }
    case RXN_GROUP:
        rx_work_walk(nd->child, ctx);
        break;
    case RXN_CONCAT:
        for (int c = nd->child; c >= 0; c = rx_nodes[c].next) {
            rx_work_walk(c, ctx);
            RxMand add; add.n = 0; add.states = 0;
            rx_mand_node(c, &add);
            for (int i = 0; i < add.n; i++) rx_mand_add(&ctx->mand, add.ids[i], add.cnts[i]);
            ctx->mand.states += add.states;
        }
        break;
    case RXN_ALT: {
        RxMand entry = ctx->mand;
        for (int c = nd->child; c >= 0; c = rx_nodes[c].next) {
            RxGenCtx bc = *ctx;
            bc.mand = entry;
            rx_work_walk(c, &bc);
        }
        RxMand am; am.n = 0; am.states = 0;
        rx_mand_node(node, &am);
        for (int i = 0; i < am.n; i++) rx_mand_add(&ctx->mand, am.ids[i], am.cnts[i]);
        ctx->mand.states += am.states;
        break;
    }
    default:
        break;
    }
}

/* ============ compile entry ============ */
static unsigned char rx_effbuf_store[8192];
static int rx_compiled_ok = 0;
static int rx_flag_g = 0, rx_flag_n = 0;

static void rx_reset_compile(void) {
    for (int i = 0; i < rx_nclasses; i++) { rxset_free(rx_classes[i]); free(rx_classes[i]); }
    rx_nclasses = 0;
    rx_nnodes = 0;
    rx_nprog = 0;
    rx_ngroups = 0;
    rx_gname_used = 0;
    rx_gdepth = 0;
    rx_cdepth = 0;
    rx_err_msg = NULL;
    rx_err_is_flag = 0;
    rx_compiled_ok = 0;
    if (!rx_stamp) rx_stamp = malloc((size_t)262144 * sizeof(int));
    memset(rx_stamp, 0, (size_t)262144 * sizeof(int));
    rx_stamp_cur = 0;
}

int rx_compile(const char *pat, unsigned long plen, const char *flags, unsigned long flen) {
    rx_reset_compile();
    rx_flag_g = 0; rx_flag_n = 0;
    int pre_i = 0, pre_s = 0, pre_x = 0;
    for (unsigned long i = 0; i < flen; i++) {
        char c = flags[i];
        if (c == 'g') rx_flag_g = 1;
        else if (c == 'n') rx_flag_n = 1;
        else if (c == 'i') pre_i = 1;
        else if (c == 'm') pre_s = 1;
        else if (c == 'p') pre_s = 1;
        else if (c == 'x') pre_x = 1;
        else if (c == 's' || c == 'l') { }
        else {
            snprintf(rx_flag_err_text, sizeof(rx_flag_err_text), "Invalid regular expression flag %c", c);
            rx_err_is_flag = 1;
            return 2;
        }
    }
    unsigned long efflen = plen + (pre_i ? 4 : 0) + (pre_s ? 4 : 0) + (pre_x ? 4 : 0);
    if (efflen > 4096) {
        rx_fail("a pattern may be at most 4096 bytes", 4096, (long)efflen);
        return 1;
    }
    unsigned long o = 0;
    if (pre_i) { memcpy(rx_effbuf_store + o, "(?i)", 4); o += 4; }
    if (pre_s) { memcpy(rx_effbuf_store + o, "(?s)", 4); o += 4; }
    if (pre_x) { memcpy(rx_effbuf_store + o, "(?x)", 4); o += 4; }
    memcpy(rx_effbuf_store + o, pat, plen);
    o += plen;
    rx_efflen = (long)o;
    rx_effbuf = rx_effbuf_store;
    /* decode */
    free(rx_pcps); free(rx_pboff);
    rx_pcps = malloc((size_t)(rx_efflen + 1) * sizeof(unsigned int));
    rx_pboff = malloc((size_t)(rx_efflen + 2) * sizeof(long));
    rx_pncp = 0;
    unsigned long pos = 0;
    while (pos < (unsigned long)rx_efflen) {
        unsigned int cp;
        int adv = rx_utf8_decode(rx_effbuf_store + pos, (unsigned long)rx_efflen - pos, &cp);
        rx_pboff[rx_pncp] = (long)pos;
        rx_pcps[rx_pncp++] = cp;
        pos += (unsigned long)adv;
    }
    rx_pboff[rx_pncp] = rx_efflen;
    rx_ppos = 0;
    rx_fl.i = 0; rx_fl.m = 0; rx_fl.s = 0; rx_fl.x = 0; rx_fl.U = 0;
    int root = rx_parse_alt();
    if (root < 0) return 1;
    if (rx_ppos < rx_pncp) {
        /* unmatched ')' */
        return rx_fail("an unmatched `)`", rx_boff(rx_ppos), rx_boff(rx_ppos + 1)), 1;
    }
    if (rx_ast_count(root) > 16384) {
        rx_fail("the pattern exceeds the 16384 node budget", 0, rx_efflen);
        return 1;
    }
    if (rx_nfa_count(root) + 1 > 16384) {
        rx_fail("the pattern needs more than 16384 NFA nodes", 0, rx_efflen);
        return 1;
    }
    rx_workload = 0;
    {
        RxGenCtx wctx;
        memset(&wctx, 0, sizeof(wctx));
        rx_work_walk(root, &wctx);
    }
    if (rx_workload >= 65532) {
        rx_fail("the pattern asks for more compile work than the budget allows", 0, rx_efflen);
        return 1;
    }
    rx_nprog = 0;
    {
        int pc = rx_emit(RXI_SAVE);
        rx_prog[pc].slot = 0;
        RxGenCtx gctx;
        memset(&gctx, 0, sizeof(gctx));
        gctx.expansion_first = 1;
        rx_gen(root, &gctx);
        pc = rx_emit(RXI_SAVE);
        rx_prog[pc].slot = 1;
        rx_emit(RXI_MATCH);
    }
    rx_compiled_ok = 1;
    return 0;
}

int rx_err_text(char *dst) {
    int n;
    if (rx_err_is_flag) {
        n = snprintf(dst, 1024, "%s", rx_flag_err_text);
    } else {
        n = snprintf(dst, 1024, "Regex failure: %s (at %ld..%ld)", rx_err_msg ? rx_err_msg : "", rx_err_x, rx_err_y);
    }
    return n;
}
int rx_ngroups_fn(void) { return rx_ngroups; }
int rx_group_name(int idx, char *dst) {
    if (idx < 1 || idx > rx_ngroups) return -1;
    if (rx_gname_off[idx - 1] < 0) return -1;
    memcpy(dst, rx_gname_buf + rx_gname_off[idx - 1], (size_t)rx_gname_len[idx - 1]);
    return rx_gname_len[idx - 1];
}
int rx_flag(int which) { return which == 0 ? rx_flag_g : rx_flag_n; }

/* ============ Pike VM ============ */
static unsigned int *rx_scps = NULL;
static long *rx_sboff = NULL;
static long rx_slen = 0;
static long long rx_spans[130];

void rx_subject(const char *s, unsigned long len) {
    free(rx_scps); free(rx_sboff);
    rx_scps = malloc((size_t)(len + 1) * sizeof(unsigned int));
    rx_sboff = malloc((size_t)(len + 2) * sizeof(long));
    rx_slen = 0;
    unsigned long pos = 0;
    while (pos < len) {
        unsigned int cp;
        int adv = rx_utf8_decode((const unsigned char *)s + pos, len - pos, &cp);
        rx_sboff[rx_slen] = (long)pos;
        rx_scps[rx_slen++] = cp;
        pos += (unsigned long)adv;
    }
    rx_sboff[rx_slen] = (long)len;
}
long long rx_subj_cps(void) { return rx_slen; }
long long rx_cp_byte(long long cp) {
    if (cp < 0) return 0;
    if (cp > rx_slen) return rx_sboff[rx_slen];
    return rx_sboff[cp];
}
long long rx_span(int idx, int which) {
    if (idx < 0 || idx > rx_ngroups) return -1;
    return rx_spans[2 * idx + which];
}

static int rx_is_word(unsigned int cp) { return rx_ranges_contains(rx_word, rx_word_n, cp); }
static int rx_assert_ok(int akind, int ml, long pos) {
    switch (akind) {
    case RXA_BOL: return pos == 0 || (ml && pos > 0 && rx_scps[pos - 1] == 10);
    case RXA_EOL: return pos == rx_slen || (pos < rx_slen && rx_scps[pos] == 10 && (ml || pos == rx_slen - 1));
    case RXA_BOS: return pos == 0;
    case RXA_EOS: return pos == rx_slen;
    case RXA_EOSNL: return pos == rx_slen || (pos == rx_slen - 1 && rx_scps[pos] == 10);
    case RXA_WB: case RXA_NWB: case RXA_WSTART: case RXA_WEND: {
        int lw = pos > 0 && rx_is_word(rx_scps[pos - 1]);
        int rw = pos < rx_slen && rx_is_word(rx_scps[pos]);
        if (akind == RXA_WB) return lw != rw;
        if (akind == RXA_NWB) return lw == rw;
        if (akind == RXA_WSTART) return !lw && rw;
        return lw && !rw;
    }
    }
    return 0;
}
static int rx_atom_match(int nl_kind, unsigned int acp, int cls, int fold, int dotall, long pos) {
    if (nl_kind == 3) return rx_assert_ok(RXA_EOL, 0, pos);
    if (nl_kind == 4) return rx_assert_ok(RXA_EOSNL, 0, pos);
    if (pos >= rx_slen) return 0;
    unsigned int cp = rx_scps[pos];
    if (nl_kind == 0) return cp == acp || (fold && rx_fold_cp(cp) == rx_fold_cp(acp));
    if (nl_kind == 1) return rxset_contains(rx_classes[cls], cp);
    return dotall || cp != 10;
}

typedef struct {
    int pc;
    int pcount;
    long long caps[130];
} RxThread;
static RxThread *rx_clist = NULL, *rx_nlist = NULL;
static int rx_caplist = 0;
static int *rx_vstamp = NULL;
static int rx_vcur = 0;
static int *rx_pkeys = NULL;
static int *rx_pvals = NULL;
static int *rx_split_idx = NULL;
static long long *rx_split_caps = NULL;
static int *rx_split_vcur = NULL;
static int rx_split_built_nprog = -1;
static void rx_build_split_index(void) {
    if (rx_split_idx && rx_split_built_nprog == rx_nprog) return;
    if (!rx_split_idx) rx_split_idx = malloc((size_t)262144 * sizeof(int));
    for (int i = 0; i < 262144; i++) rx_split_idx[i] = -1;
    int cnt = 0;
    for (int pc = 0; pc < rx_nprog; pc++) if (rx_prog[pc].op == RXI_SPLIT) rx_split_idx[pc] = cnt++;
    free(rx_split_caps); free(rx_split_vcur);
    rx_split_caps = malloc((size_t)(cnt ? cnt : 1) * 130 * sizeof(long long));
    rx_split_vcur = malloc((size_t)(cnt ? cnt : 1) * sizeof(int));
    for (int i = 0; i < cnt; i++) rx_split_vcur[i] = -1;
    rx_split_built_nprog = rx_nprog;
}

static void rx_thread_push(RxThread **list, int *n, int pc, int pcount, const long long *caps) {
    if (*n >= rx_caplist) {
        rx_caplist = rx_caplist ? rx_caplist * 2 : 256;
        rx_clist = realloc(rx_clist, (size_t)rx_caplist * sizeof(RxThread));
        rx_nlist = realloc(rx_nlist, (size_t)rx_caplist * sizeof(RxThread));
        if (list == &rx_clist) { /* pointers refreshed below by caller pattern */ }
    }
    RxThread *t = &(*list)[*n];
    t->pc = pc;
    t->pcount = pcount;
    memcpy(t->caps, caps, sizeof(t->caps));
    (*n)++;
}

static int rx_stack_pc[32768];
static int rx_stack_cnt[32768];
static long long rx_stack_caps[32768][130];
static void rx_add_thread(RxThread **list, int *n, int pc, int pcount, const long long *caps, long pos) {
    int *stack_pc = rx_stack_pc;
    int *stack_cnt = rx_stack_cnt;
    long long (*stack_caps)[130] = rx_stack_caps;
    int sp = 0;
    stack_pc[sp] = pc; stack_cnt[sp] = pcount;
    memcpy(stack_caps[sp], caps, sizeof(stack_caps[sp]));
    sp++;
    while (sp > 0) {
        sp--;
        int cpc = stack_pc[sp];
        int ccnt = stack_cnt[sp];
        long long ccaps[130];
        memcpy(ccaps, stack_caps[sp], sizeof(ccaps));
        RxInst *in = &rx_prog[cpc];
        if (in->op == RXI_SPLIT) {
            int sidx = rx_split_idx ? rx_split_idx[cpc] : -1;
            if (sidx >= 0) {
                if (rx_split_vcur[sidx] == rx_vcur && memcmp(rx_split_caps + (size_t)sidx * 130, ccaps, sizeof(ccaps)) == 0) continue;
                rx_split_vcur[sidx] = rx_vcur;
                memcpy(rx_split_caps + (size_t)sidx * 130, ccaps, sizeof(ccaps));
            }
            if (sp < 32767) {
                stack_pc[sp] = in->y; stack_cnt[sp] = 0; memcpy(stack_caps[sp], ccaps, sizeof(ccaps)); sp++;
                stack_pc[sp] = in->x; stack_cnt[sp] = 0; memcpy(stack_caps[sp], ccaps, sizeof(ccaps)); sp++;
            }
            continue;
        }
        if (in->op == RXI_JMP) {
            if (sp < 32768) { stack_pc[sp] = in->x; stack_cnt[sp] = 0; memcpy(stack_caps[sp], ccaps, sizeof(ccaps)); sp++; }
            continue;
        }
        if (in->op == RXI_POSSESS) {
            int key = cpc * 8192 + ccnt;
            int slot = (unsigned int)key * 2654435761u % 65536;
            int seen = 0;
            for (int probe = 0; probe < 64; probe++) {
                int s2 = (slot + probe) % 65536;
                if (rx_pvals[s2] == rx_vcur && rx_pkeys[s2] == key) { seen = 1; break; }
                if (rx_pvals[s2] != rx_vcur) { rx_pvals[s2] = rx_vcur; rx_pkeys[s2] = key; break; }
            }
            if (seen) continue;
            if (in->nl_kind == 3 || in->nl_kind == 4) {
                if (rx_atom_match(in->nl_kind, 0, -1, 0, 0, pos) || in->pmin == 0) {
                    if (sp < 32768) { stack_pc[sp] = cpc + 1; stack_cnt[sp] = 0; memcpy(stack_caps[sp], ccaps, sizeof(ccaps)); sp++; }
                }
                continue;
            }
            int can_more = (in->pmax < 0 || ccnt < in->pmax) && rx_atom_match(in->nl_kind, in->cp, in->cls, in->fold, in->dotall, pos);
            if (!can_more && ccnt >= in->pmin) {
                if (sp < 32768) { stack_pc[sp] = cpc + 1; stack_cnt[sp] = 0; memcpy(stack_caps[sp], ccaps, sizeof(ccaps)); sp++; }
            }
            if (can_more) rx_thread_push(list, n, cpc, ccnt, ccaps);
            continue;
        }
        if (rx_vstamp[cpc] == rx_vcur) continue;
        rx_vstamp[cpc] = rx_vcur;
        switch (in->op) {
        case RXI_JMP:
            if (sp < 32768) { stack_pc[sp] = in->x; stack_cnt[sp] = 0; memcpy(stack_caps[sp], ccaps, sizeof(ccaps)); sp++; }
            break;
        case RXI_SPLIT:
            if (sp < 32767) {
                stack_pc[sp] = in->y; stack_cnt[sp] = 0; memcpy(stack_caps[sp], ccaps, sizeof(ccaps)); sp++;
                stack_pc[sp] = in->x; stack_cnt[sp] = 0; memcpy(stack_caps[sp], ccaps, sizeof(ccaps)); sp++;
            }
            break;
        case RXI_SAVE: {
            long long ncaps[130];
            memcpy(ncaps, ccaps, sizeof(ncaps));
            ncaps[in->slot] = pos;
            if (sp < 32768) { stack_pc[sp] = cpc + 1; stack_cnt[sp] = 0; memcpy(stack_caps[sp], ncaps, sizeof(ncaps)); sp++; }
            break;
        }
        case RXI_ASSERT:
            if (rx_assert_ok(in->akind, in->ml, pos)) {
                if (sp < 32768) { stack_pc[sp] = cpc + 1; stack_cnt[sp] = 0; memcpy(stack_caps[sp], ccaps, sizeof(ccaps)); sp++; }
            }
            break;
        case RXI_NEGLOOK:
            if (!rx_atom_match(in->nl_kind, in->cp, in->cls, in->fold, in->dotall, pos)) {
                if (sp < 32768) { stack_pc[sp] = cpc + 1; stack_cnt[sp] = 0; memcpy(stack_caps[sp], ccaps, sizeof(ccaps)); sp++; }
            }
            break;
        default:
            rx_thread_push(list, n, cpc, 0, ccaps);
            break;
        }
    }
}

int rx_search_from(long long start_cp) {
    if (!rx_compiled_ok) return 0;
    if (!rx_vstamp) {
        rx_vstamp = malloc((size_t)262144 * sizeof(int));
        rx_pkeys = malloc((size_t)65536 * sizeof(int));
        rx_pvals = malloc((size_t)65536 * sizeof(int));
    }
    memset(rx_vstamp, 0, (size_t)262144 * sizeof(int));
    memset(rx_pvals, 0, (size_t)65536 * sizeof(int));
    rx_build_split_index();
    rx_vcur = 0;
    int nclist = 0, nnlist = 0;
    long long matched[130];
    int have_match = 0;
    for (int i = 0; i < 130; i++) matched[i] = -1;
    long long init_caps[130];
    for (long pos = (long)start_cp; pos <= rx_slen; pos++) {
        rx_vcur++;
        if (!have_match) {
            for (int i = 0; i < 130; i++) init_caps[i] = -1;
            rx_add_thread(&rx_clist, &nclist, 0, 0, init_caps, pos);
        }
        nnlist = 0;
        rx_vcur++;
        for (int ti = 0; ti < nclist; ti++) {
            RxThread *t = &rx_clist[ti];
            RxInst *in = &rx_prog[t->pc];
            if (in->op == RXI_MATCH) {
                memcpy(matched, t->caps, sizeof(matched));
                have_match = 1;
                break;
            }
            if (pos >= rx_slen) continue;
            unsigned int cp = rx_scps[pos];
            int adv = 0;
            int npc = t->pc + 1;
            int ncnt = 0;
            if (in->op == RXI_CHAR) adv = (cp == in->cp) || (in->fold && rx_fold_cp(cp) == rx_fold_cp(in->cp));
            else if (in->op == RXI_CLASS) adv = rxset_contains(rx_classes[in->cls], cp);
            else if (in->op == RXI_DOT) adv = in->dotall || cp != 10;
            else if (in->op == RXI_POSSESS) {
                if ((in->pmax < 0 || t->pcount < in->pmax) && rx_atom_match(in->nl_kind, in->cp, in->cls, in->fold, in->dotall, pos)) {
                    adv = 1;
                    npc = t->pc;
                    ncnt = t->pcount + 1;
                }
            }
            if (adv) {
                long long caps_copy[130];
                memcpy(caps_copy, t->caps, sizeof(caps_copy));
                rx_add_thread(&rx_nlist, &nnlist, npc, ncnt, caps_copy, pos + 1);
            }
        }
        RxThread *tmp = rx_clist; rx_clist = rx_nlist; rx_nlist = tmp;
        nclist = nnlist;
        if (nclist == 0 && have_match) break;
    }
    if (!have_match) return 0;
    for (int i = 0; i < 130; i++) rx_spans[i] = matched[i];
    return 1;
}
