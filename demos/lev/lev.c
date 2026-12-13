/* C baseline for the Levenshtein race: same batch interface and
 * symbol semantics as slev (UTF-8 code points by default, invalid
 * byte = own symbol; --bytes for raw bytes). Two-row DP and Myers
 * bit-vector (pattern <= 64 symbols). Bench-only reference. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

static uint32_t *sym_a, *sym_b, *row0, *row1;
static size_t cap;

static size_t decode(const unsigned char *src, size_t n, uint32_t *dst, int bytes_mode) {
    size_t out = 0, i = 0;
    if (bytes_mode) {
        for (i = 0; i < n; i++) dst[out++] = src[i];
        return out;
    }
    while (i < n) {
        unsigned b0 = src[i];
        if (b0 < 128) { dst[out++] = b0; i += 1; }
        else if (b0 >= 194 && b0 <= 223 && i + 1 < n && src[i+1] >= 128 && src[i+1] <= 191) {
            dst[out++] = (b0 - 192) * 64 + (src[i+1] - 128); i += 2;
        } else if (b0 >= 224 && b0 <= 239 && i + 2 < n && src[i+1] >= 128 && src[i+1] <= 191 && src[i+2] >= 128 && src[i+2] <= 191) {
            dst[out++] = (b0 - 224) * 4096 + (src[i+1] - 128) * 64 + (src[i+2] - 128); i += 3;
        } else if (b0 >= 240 && b0 <= 244 && i + 3 < n && src[i+1] >= 128 && src[i+1] <= 191 && src[i+2] >= 128 && src[i+2] <= 191 && src[i+3] >= 128 && src[i+3] <= 191) {
            dst[out++] = (b0 - 240) * 262144 + (src[i+1] - 128) * 4096 + (src[i+2] - 128) * 64 + (src[i+3] - 128); i += 4;
        } else { dst[out++] = b0; i += 1; }
    }
    return out;
}

static size_t lev_dp(const uint32_t *a, size_t na, const uint32_t *b, size_t nb) {
    const uint32_t *x = a, *y = b;
    size_t nx = na, ny = nb;
    if (nb < na) { x = b; nx = nb; y = a; ny = na; }
    for (size_t j = 0; j <= nx; j++) row0[j] = (uint32_t)j;
    for (size_t i = 1; i <= ny; i++) {
        row1[0] = (uint32_t)i;
        for (size_t j = 1; j <= nx; j++) {
            uint32_t cost = (y[i-1] == x[j-1]) ? 0 : 1;
            uint32_t v = row0[j] + 1;
            if (row1[j-1] + 1 < v) v = row1[j-1] + 1;
            if (row0[j-1] + cost < v) v = row0[j-1] + cost;
            row1[j] = v;
        }
        uint32_t *tmp = row0; row0 = row1; row1 = tmp;
    }
    return row0[nx];
}

static size_t lev_bit(const uint32_t *a, size_t na, const uint32_t *b, size_t nb) {
    const uint32_t *p = a, *t = b;
    size_t m = na, n = nb;
    if (nb < na) { p = b; m = nb; t = a; n = na; }
    if (m == 0) return n;
    /* masks in row0 area: pairs (sym, mask_lo, mask_hi) */
    size_t nmask = 0;
    for (size_t i = 0; i < m; i++) {
        uint32_t s = p[i];
        uint64_t bit = 1ULL << i;
        size_t k;
        for (k = 0; k < nmask; k++) {
            if (row0[k*3] == s) {
                uint64_t cur = ((uint64_t)row0[k*3+2] << 32) | row0[k*3+1];
                cur |= bit;
                row0[k*3+1] = (uint32_t)cur; row0[k*3+2] = (uint32_t)(cur >> 32);
                break;
            }
        }
        if (k == nmask) {
            row0[k*3] = s; row0[k*3+1] = (uint32_t)bit; row0[k*3+2] = (uint32_t)(bit >> 32);
            nmask++;
        }
    }
    uint64_t topbit = 1ULL << (m - 1);
    uint64_t pv = ~0ULL, mv = 0;
    size_t score = m;
    for (size_t ti = 0; ti < n; ti++) {
        uint32_t s = t[ti];
        uint64_t eq = 0;
        for (size_t k = 0; k < nmask; k++) {
            if (row0[k*3] == s) { eq = ((uint64_t)row0[k*3+2] << 32) | row0[k*3+1]; break; }
        }
        uint64_t xv = eq | mv;
        uint64_t xh = (((eq & pv) + pv) ^ pv) | eq;
        uint64_t ph = mv | ~(xh | pv);
        uint64_t mh = pv & xh;
        if (ph & topbit) score++;
        if (mh & topbit) score--;
        ph = (ph << 1) | 1;
        mh <<= 1;
        pv = mh | ~(xv | ph);
        mv = ph & xv;
    }
    return score;
}

static size_t dist_spans(const unsigned char *pa, size_t la, const unsigned char *pb, size_t lb, int bytes_mode, int algo) {
    size_t na = decode(pa, la, sym_a, bytes_mode);
    size_t nb = decode(pb, lb, sym_b, bytes_mode);
    size_t shorter = na < nb ? na : nb;
    if (algo == 2 && shorter <= 64) return lev_bit(sym_a, na, sym_b, nb);
    if (algo == 0 && shorter <= 64) return lev_bit(sym_a, na, sym_b, nb);
    return lev_dp(sym_a, na, sym_b, nb);
}

int main(int argc, char **argv) {
    int bytes_mode = 0, algo = 0, batch = 0;
    const char *pa = NULL, *pb = NULL;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--bytes") == 0) bytes_mode = 1;
        else if (strcmp(argv[i], "--batch") == 0) batch = 1;
        else if (strcmp(argv[i], "--algo") == 0 && i + 1 < argc) {
            i++;
            if (strcmp(argv[i], "dp") == 0) algo = 1;
            else if (strcmp(argv[i], "bit") == 0) algo = 2;
            else algo = 0;
        } else if (!pa) pa = argv[i];
        else if (!pb) pb = argv[i];
    }
    cap = 1 << 20;
    sym_a = malloc(cap * 4); sym_b = malloc(cap * 4);
    row0 = malloc(cap * 4); row1 = malloc(cap * 4);
    if (batch) {
        size_t capbuf = 1 << 20, len = 0;
        unsigned char *data = malloc(capbuf);
        for (;;) {
            if (len == capbuf) { capbuf *= 2; data = realloc(data, capbuf); }
            size_t got = fread(data + len, 1, capbuf - len, stdin);
            len += got;
            if (got == 0) break;
        }
        size_t i = 0;
        while (i < len) {
            size_t ls = i;
            while (i < len && data[i] != '\n') i++;
            size_t le = i;
            if (le > ls && data[le-1] == '\r') le--;
            size_t tab = le;
            for (size_t k = ls; k < le; k++) if (data[k] == '\t') { tab = k; break; }
            size_t d;
            if (tab == le) d = dist_spans(data + ls, le - ls, data, 0, bytes_mode, algo);
            else d = dist_spans(data + ls, tab - ls, data + tab + 1, le - tab - 1, bytes_mode, algo);
            printf("%zu\n", d);
            i++;
        }
        return 0;
    }
    if (!pa || !pb) return 2;
    printf("%zu\n", dist_spans((const unsigned char *)pa, strlen(pa), (const unsigned char *)pb, strlen(pb), bytes_mode, algo));
    return 0;
}
