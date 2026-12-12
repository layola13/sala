/* Minimal C platform shim for sajq: process entry, file slurp, stderr,
 * and decimal number comparison. All JSON/filter logic lives in sajq.sla. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern int sla__sajq_run(int argc, char **argv);

int main(int argc, char **argv)
{
    return sla__sajq_run(argc, argv);
}

char *arg_at(char **argv, unsigned long index) { return argv[index]; }
FILE *standard_input(void) { return stdin; }
FILE *standard_output(void) { return stdout; }
FILE *open_input(const char *path) { return fopen(path, "rb"); }
void *null_pointer(void) { return NULL; }
void *resize_buffer(void *buf, unsigned long size) { return realloc(buf, size); }

char *read_all(FILE *file, unsigned long *size_out)
{
    size_t cap = 65536;
    size_t len = 0;
    char *buf = malloc(cap);
    if (!buf) return NULL;
    for (;;) {
        if (len == cap) {
            cap *= 2;
            char *bigger = realloc(buf, cap);
            if (!bigger) { free(buf); return NULL; }
            buf = bigger;
        }
        size_t got = fread(buf + len, 1, cap - len, file);
        len += got;
        if (got == 0) break;
    }
    if (ferror(file)) { free(buf); return NULL; }
    *size_out = len;
    return buf;
}

void err_write(const char *buf, unsigned long len)
{
    fwrite(buf, 1, len, stderr);
}

/* Fixed diagnostics: 0 usage, 1 filter compile error, 2 JSON parse error,
 * 3 runtime type error, 4 input file error. */
void err_msg(int kind)
{
    const char *msg = "sajq: error\n";
    if (kind == 0) msg = "usage: sajq [-cr] FILTER [FILE...]\n";
    if (kind == 1) msg = "sajq: filter compile error\n";
    if (kind == 2) msg = "sajq: JSON parse error\n";
    if (kind == 3) msg = "sajq: runtime type error\n";
    if (kind == 4) msg = "sajq: cannot read input file\n";
    fwrite(msg, 1, strlen(msg), stderr);
}

/* Format |x| for a JSON number token as a computed jq number: shortest
 * digit string that round-trips (Gay dtoa style), laid out fixed unless
 * the decimal point falls at or below -4, or at 17+ with at least 16
 * trailing zeros implied; scientific form uses lowercase e and a
 * two-digit signed exponent. Writes into dst (>= 64 bytes). */
int fmt_abs_number(const char *src, unsigned long len, char *dst)
{
    char buf[160];
    char tmp[64];
    if (len >= sizeof(buf)) len = sizeof(buf) - 1;
    memcpy(buf, src, len); buf[len] = '\0';
    double x = strtod(buf, NULL);
    if (x < 0) x = -x;
    if (x == 0) { dst[0] = '0'; dst[1] = '\0'; return 1; }
    char digits[32];
    int nd = 0;
    long decpt = 0;
    int prec;
    for (prec = 0; prec <= 16; prec++) {
        snprintf(tmp, sizeof(tmp), "%.*e", prec, x);
        if (strtod(tmp, NULL) != x) continue;
        const char *p = tmp;
        nd = 0;
        for (; *p && *p != 'e' && *p != 'E'; p++) {
            if (*p >= '0' && *p <= '9' && nd < 31) digits[nd++] = *p;
        }
        decpt = strtol(p + 1, NULL, 10) + 1;
        while (nd > 1 && digits[nd - 1] == '0') nd--;
        break;
    }
    if (prec > 16) {
        snprintf(tmp, sizeof(tmp), "%.16e", x);
        const char *p = tmp;
        nd = 0;
        for (; *p && *p != 'e' && *p != 'E'; p++) {
            if (*p >= '0' && *p <= '9' && nd < 31) digits[nd++] = *p;
        }
        decpt = strtol(p + 1, NULL, 10) + 1;
        while (nd > 1 && digits[nd - 1] == '0') nd--;
    }
    int n = 0;
    long expv = decpt - 1;
    if (decpt <= -4 || (decpt >= 17 && decpt - nd >= 16)) {
        dst[n++] = digits[0];
        if (nd > 1) {
            dst[n++] = '.';
            for (int i = 1; i < nd; i++) dst[n++] = digits[i];
        }
        dst[n++] = 'e';
        dst[n++] = expv < 0 ? '-' : '+';
        long ae = expv < 0 ? -expv : expv;
        if (ae < 10) dst[n++] = '0';
        n += snprintf(dst + n, 16, "%ld", ae);
    } else if (decpt <= 0) {
        dst[n++] = '0';
        dst[n++] = '.';
        for (long i = 0; i < -decpt; i++) dst[n++] = '0';
        for (int i = 0; i < nd; i++) dst[n++] = digits[i];
    } else if (decpt >= nd) {
        for (int i = 0; i < nd; i++) dst[n++] = digits[i];
        for (long i = nd; i < decpt; i++) dst[n++] = '0';
    } else {
        for (long i = 0; i < decpt; i++) dst[n++] = digits[i];
        dst[n++] = '.';
        for (long i = decpt; i < nd; i++) dst[n++] = digits[i];
    }
    dst[n] = '\0';
    return n;
}

/* Compare two JSON number tokens numerically. Returns -1, 0, 1. */
int cmp_number(const char *a, unsigned long alen, const char *b, unsigned long blen)
{
    char abuf[128];
    char bbuf[128];
    if (alen >= sizeof(abuf) || blen >= sizeof(bbuf)) return 0;
    memcpy(abuf, a, alen); abuf[alen] = '\0';
    memcpy(bbuf, b, blen); bbuf[blen] = '\0';
    double x = strtod(abuf, NULL);
    double y = strtod(bbuf, NULL);
    if (x < y) return -1;
    if (x > y) return 1;
    return 0;
}
