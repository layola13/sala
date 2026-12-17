/* Minimal C platform shim for sajq: process entry, file slurp, stderr,
 * and decimal number comparison. All JSON/filter logic lives in sajq.sla. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <sys/resource.h>

extern int sla__sajq_run(int argc, char **argv);

/* Deep constructed values recurse natively in sajq (print/ser/eval);
 * raise our own soft stack limit toward 256MB so the depth guards in
 * sajq.sla, not the kernel default 8MB, decide the boundary. Failure
 * is ignored: sajq.sla tiers its guard thresholds by stack_soft_bytes. */
static void raise_stack_limit(void)
{
    struct rlimit rl;
    if (getrlimit(RLIMIT_STACK, &rl) != 0) return;
    rlim_t want = (rlim_t)256 * 1024 * 1024;
    if (rl.rlim_max != RLIM_INFINITY && rl.rlim_max < want)
        want = rl.rlim_max;
    if (rl.rlim_cur < want) {
        rl.rlim_cur = want;
        (void)setrlimit(RLIMIT_STACK, &rl);
    }
}

unsigned long stack_soft_bytes(void)
{
    struct rlimit rl;
    if (getrlimit(RLIMIT_STACK, &rl) != 0) return 8388608UL;
    if (rl.rlim_cur == RLIM_INFINITY) return 268435456UL;
    return (unsigned long)rl.rlim_cur;
}

int main(int argc, char **argv)
{
    raise_stack_limit();
    return sla__sajq_run(argc, argv);
}

char *arg_at(char **argv, unsigned long index) { return argv[index]; }
void arg_set(char **argv, unsigned long index, char *value) { argv[index] = value; }

/* Lossy UTF-8 decode of one argv string into a fresh buffer, mirroring
 * bjq's startup decode of every argument (maximal-subpart replacement
 * with U+FFFD). */
char *lossy_cstr(const char *s)
{
    size_t n = strlen(s);
    char *buf = malloc(n * 3 + 1);
    if (!buf) return (char *)s;
    size_t i = 0, o = 0;
    while (i < n) {
        unsigned char b = (unsigned char)s[i];
        if (b < 128) { buf[o++] = (char)b; i++; continue; }
        int need = 0;
        if (b >= 194 && b <= 223) need = 2;
        if (b >= 224 && b <= 239) need = 3;
        if (b >= 240 && b <= 244) need = 4;
        int lo = 128, hi = 191;
        if (b == 224) lo = 160;
        if (b == 237) hi = 159;
        if (b == 240) lo = 144;
        if (b == 244) hi = 143;
        int consumed = 1;
        if (need >= 2 && i + 1 < n) {
            unsigned char b2 = (unsigned char)s[i + 1];
            if (b2 >= lo && b2 <= hi) {
                consumed = 2;
                if (need >= 3 && i + 2 < n) {
                    unsigned char b3 = (unsigned char)s[i + 2];
                    if (b3 >= 128 && b3 <= 191) {
                        consumed = 3;
                        if (need == 4 && i + 3 < n) {
                            unsigned char b4 = (unsigned char)s[i + 3];
                            if (b4 >= 128 && b4 <= 191) consumed = 4;
                        }
                    }
                }
            }
        }
        if (need != 0 && consumed == need) {
            memcpy(buf + o, s + i, need);
            o += need;
        } else {
            buf[o++] = (char)239;
            buf[o++] = (char)191;
            buf[o++] = (char)189;
        }
        i += consumed;
    }
    buf[o] = 0;
    return buf;
}
FILE *standard_input(void) { return stdin; }
FILE *standard_output(void) { return stdout; }
FILE *standard_error(void) { return stderr; }

static int g_io_errno = 0;

FILE *open_input(const char *path)
{
    FILE *f = fopen(path, "rb");
    if (!f) g_io_errno = errno;
    return f;
}
void *null_pointer(void) { return NULL; }
void *resize_buffer(void *buf, unsigned long size) { return realloc(buf, size); }

char *read_all(FILE *file, unsigned long *size_out)
{
    size_t cap = 65536;
    size_t len = 0;
    char *buf = malloc(cap);
    if (!buf) { g_io_errno = ENOMEM; return NULL; }
    for (;;) {
        if (len == cap) {
            cap *= 2;
            char *bigger = realloc(buf, cap);
            if (!bigger) { g_io_errno = ENOMEM; free(buf); return NULL; }
            buf = bigger;
        }
        size_t got = fread(buf + len, 1, cap - len, file);
        len += got;
        if (got == 0) break;
    }
    if (ferror(file)) { g_io_errno = errno; free(buf); return NULL; }
    *size_out = len;
    return buf;
}

void err_write(const char *buf, unsigned long len)
{
    fwrite(buf, 1, len, stderr);
}

/* Fixed diagnostics: 0 usage, 1 filter compile error, 2 JSON parse error,
 * 3 runtime error fallback, 4 input file error fallback, 5 raw-output0
 * NUL string, 6 capacity exceeded (sajq arena limit, muse 54688).
 * Wording mirrors bjq modulo the program name. */
void err_msg(int kind)
{
    const char *msg = "sajq: error\n";
    if (kind == 0) msg = "sajq: usage error, try --help\n";
    if (kind == 1) msg = "sajq: compile error: expected a value\n";
    if (kind == 2) msg = "sajq: parse error: invalid JSON\n";
    if (kind == 3) msg = "sajq: error: runtime error\n";
    if (kind == 4) msg = "sajq: cannot read input file\n";
    if (kind == 5) msg = "sajq: error: Cannot dump a string containing NUL with --raw-output0 option\n";
    if (kind == 6) msg = "sajq: error: capacity exceeded\n";
    fwrite(msg, 1, strlen(msg), stderr);
}

/* File diagnostics: kind 0 reports the captured errno, 1 invalid JSON
 * content, 2 content that is not UTF-8, 3 capacity exceeded. */
void err_file_kind(const char *path, int kind)
{
    const char *what = "invalid JSON";
    if (kind == 0) what = strerror(g_io_errno);
    if (kind == 2) what = "not UTF-8";
    if (kind == 3) what = "capacity exceeded";
    fwrite("sajq: ", 1, 6, stderr);
    fwrite(path, 1, strlen(path), stderr);
    fwrite(": ", 1, 2, stderr);
    fwrite(what, 1, strlen(what), stderr);
    fputc('\n', stderr);
}

void err_error_prefix(void)
{
    fwrite("sajq: error: ", 1, 13, stderr);
}

void err_write_nl(void)
{
    fputc('\n', stderr);
}

/* Filter compile diagnostics by code (sla slot 92); wording mirrors
 * bjq's compile-error catalog. */
void err_compile(int code)
{
    const char *msg = "expected a value";
    switch (code) {
    case 2: msg = "empty query"; break;
    case 3: msg = "trailing text after the query"; break;
    case 4: msg = "a name that is not a builtin"; break;
    case 5: msg = "undefined variable"; break;
    case 6: msg = "expected an object key"; break;
    case 7: msg = "expected a field name after a dot"; break;
    case 8: msg = "unterminated string"; break;
    case 9: msg = "unknown string escape"; break;
    case 10: msg = "bad unicode escape"; break;
    case 11: msg = "expected a pattern"; break;
    case 12: msg = "unknown format name"; break;
    case 13: msg = "unexpected end of query"; break;
    case 14: msg = "expected exponent digits"; break;
    case 15: msg = "this builtin needs an argument"; break;
    case 16: msg = "this builtin needs two arguments"; break;
    case 17: msg = "too many arguments to a function"; break;
    case 18: msg = "too few arguments to a function"; break;
    case 19: msg = "wrong number of arguments to a function"; break;
    case 20: msg = "expected a comma or a closing brace"; break;
    case 21: msg = "expected a keyword"; break;
    case 22: msg = "expected a function name after def"; break;
    case 23: msg = "expected a parameter name"; break;
    case 24: msg = "the filter file is not UTF-8"; break;
    case 25: msg = "Cannot use a non-string literal as an object key"; break;
    case 26: msg = "del needs a path argument"; break;
    case 27: msg = "invalid numeric literal"; break;
    case 28: msg = "query nests more than 64 levels deep"; break;
    case 29: msg = "expected a pattern key"; break;
    case 30: msg = "expected a variable name in a pattern"; break;
    case 31: msg = "a computed key needs a colon after it"; break;
    case 32: msg = "slice needs at least one bound"; break;
    case 33: msg = "expected a variable name after a dollar sign"; break;
    case 99: msg = "capacity exceeded"; break;
    default: break;
    }
    fwrite("sajq: compile error: ", 1, 21, stderr);
    fwrite(msg, 1, strlen(msg), stderr);
    fputc('\n', stderr);
}

/* Format a bjq-style runtime error message into dst (>= 128 bytes).
 * Types: 0 null, 1/2 boolean, 3 number, 4 string, 5 array, 6 object. */
static const char *err_type_name(int t)
{
    switch (t) {
    case 0: return "null";
    case 1: case 2: return "boolean";
    case 3: return "number";
    case 4: return "string";
    case 5: return "array";
    default: return "object";
    }
}

static const char *err_type_article(int t)
{
    if (t == 0) return "";
    if (t == 5 || t == 6) return "an ";
    return "a ";
}

int fmt_err_msg(char *dst, int code, int t1, int t2)
{
    int n = 0;
#define PUTS(s) do { const char *p = (s); while (*p) dst[n++] = *p++; } while (0)
    switch (code) {
    case 0:
        PUTS("Cannot index "); PUTS(err_type_article(t1)); PUTS(err_type_name(t1));
        PUTS(" with "); PUTS(err_type_article(t2)); PUTS(err_type_name(t2));
        break;
    case 1:
        PUTS("Cannot iterate over "); PUTS(err_type_article(t1)); PUTS(err_type_name(t1));
        break;
    case 2:
        PUTS("Cannot slice "); PUTS(err_type_article(t1)); PUTS(err_type_name(t1));
        break;
    case 3: PUTS("Start and end indices of a slice must be numbers"); break;
    case 4: PUTS("these two values cannot be added"); break;
    case 5: PUTS("these two values cannot be subtracted"); break;
    case 6: PUTS("these two values cannot be multiplied"); break;
    case 7: PUTS("these two values cannot be divided"); break;
    case 8: PUTS("the divisor is zero"); break;
    case 9: PUTS("these two values cannot take a remainder"); break;
    case 10: PUTS("the remainder's divisor is zero"); break;
    case 11: PUTS("Cannot negate a non-number"); break;
    case 12:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" has no length");
        break;
    case 13: PUTS("Cannot use a non-string as an object key"); break;
    case 15: PUTS("limit doesn't support negative count"); break;
    case 16: PUTS("nth doesn't support negative indices"); break;
    case 17:
        PUTS("range needs numbers, not "); PUTS(err_type_article(t1)); PUTS(err_type_name(t1));
        break;
    case 18: PUTS("until ran too long"); break;
    case 19: PUTS("repeat ran too long"); break;
    case 20: PUTS("while ran too long"); break;
    case 21:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" has no keys");
        break;
    case 22:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" has no UTF-8 byte length");
        break;
    case 23: PUTS("an array's has takes a number"); break;
    case 24: PUTS("an object's has takes a string"); break;
    case 25:
        PUTS("Cannot check whether "); PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" has a key");
        break;
    case 26: PUTS("these two values cannot have their containment checked"); break;
    case 27:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" cannot be sorted");
        break;
    case 28: PUTS("combinations needs a count"); break;
    case 29: PUTS("from_entries needs an array of objects"); break;
    case 30: PUTS("Invalid path expression"); break;
    case 31: PUTS("Out of bounds negative array index"); break;
    case 32: PUTS("Cannot slice this value"); break;
    case 33: PUTS("A slice of an array can only be assigned another array"); break;
    case 34: PUTS("Cannot index with a value that is neither a string nor a number"); break;
    case 35:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" has no floor");
        break;
    case 36:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" has no rounding");
        break;
    case 37:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" is not a number");
        break;
    case 38: PUTS("a string that is not a number"); break;
    case 39:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" has no ASCII case");
        break;
    case 40: PUTS("split input and separator must be strings"); break;
    case 41:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" cannot be split");
        break;
    case 42: PUTS("join separator must be a string"); break;
    case 43:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" cannot be joined");
        break;
    case 44: PUTS("startswith/endswith requires string inputs"); break;
    case 45:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" has no prefix");
        break;
    case 46: PUTS("ltrimstr/rtrimstr needs a string"); break;
    case 47:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" cannot be exploded");
        break;
    case 48:
        PUTS("implode needs numbers, not "); PUTS(err_type_article(t1)); PUTS(err_type_name(t1));
        break;
    case 49:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" cannot be imploded");
        break;
    case 50: PUTS("invalid JSON in fromjson"); break;
    case 51:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" cannot be parsed as JSON");
        break;
    case 52:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" is not valid in a csv row");
        break;
    case 53:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" cannot be csv-formatted, only array");
        break;
    case 54: PUTS("string is not valid base64 data"); break;
    case 55: PUTS("trailing base64 byte found"); break;
    case 56:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" can not be escaped for shell");
        break;
    case 57:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" cannot be matched against a regex");
        break;
    case 58:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" cannot be substituted in");
        break;
    case 59:
        PUTS("Regex must be a string, not "); PUTS(err_type_article(t1)); PUTS(err_type_name(t1));
        break;
    case 60:
        PUTS("Regex flags must be a string, not "); PUTS(err_type_article(t1)); PUTS(err_type_name(t1));
        break;
    case 61:
        PUTS("a string and "); PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" cannot be added");
        break;
    case 62:
        PUTS("Cannot search "); PUTS(err_type_article(t1)); PUTS(err_type_name(t1));
        break;
    case 63:
        PUTS("Cannot search a string for "); PUTS(err_type_article(t1)); PUTS(err_type_name(t1));
        break;
    case 64: PUTS("recursion limit exceeded"); break;
    case 65:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" has no absolute value");
        break;
    case 66:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" is not a date string");
        break;
    case 67:
        PUTS(err_type_article(t1)); PUTS(err_type_name(t1)); PUTS(" is not a number of seconds");
        break;
    case 68: PUTS("the date's seconds are out of range"); break;
    default: PUTS("sajq: capacity exceeded"); break;
    }
#undef PUTS
    return n;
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
    char *big = NULL;
    const char *tok = buf;
    if (len >= sizeof(buf)) {
        big = (char *)malloc(len + 1);
        if (!big) return -1;
        memcpy(big, src, len); big[len] = '\0'; tok = big;
    } else { memcpy(buf, src, len); buf[len] = '\0'; }
    double x = strtod(tok, NULL);
    if (big) free(big);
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

/* Compare two JSON number tokens exactly (decimal, jq decNumber
 * semantics for literal values). Returns -1, 0, 1. Tokens are
 * validated JSON numbers; comparison is done in place on the token
 * text so arbitrarily long tokens compare correctly. */
struct decnum {
    int neg;
    const char *dig;      /* first digit char (int part start) */
    unsigned long ndig;   /* digits in int+frac, leading zeros stripped */
    unsigned long lead;   /* leading zeros stripped count */
    unsigned long intlen; /* int part length */
    long exp10;           /* value = D * 10^exp10, D = stripped digits */
    int zero;
    int inf;
};

static int dec_digit_at(const struct decnum *d, unsigned long k)
{
    /* k-th digit of the stripped digit string, 0 past the end. */
    unsigned long pos = d->lead + k;
    if (pos < d->intlen) return d->dig[pos] - '0';
    /* frac digits follow the '.' at dig[intlen] */
    return d->dig[pos + 1] - '0';
}

static void dec_parse(const char *s, unsigned long len, struct decnum *d)
{
    unsigned long p = 0;
    d->neg = 0;
    if (p < len && s[p] == '-') { d->neg = 1; p++; }
    d->dig = s + p;
    unsigned long istart = p;
    while (p < len && s[p] >= '0' && s[p] <= '9') p++;
    d->intlen = p - istart;
    unsigned long fraclen = 0;
    if (p < len && s[p] == '.') {
        p++;
        unsigned long fstart = p;
        while (p < len && s[p] >= '0' && s[p] <= '9') p++;
        fraclen = p - fstart;
    }
    long expv = 0;
    if (p < len && (s[p] == 'e' || s[p] == 'E')) {
        p++;
        int eneg = 0;
        if (p < len && s[p] == '+') p++;
        if (p < len && s[p] == '-') { eneg = 1; p++; }
        long e = 0;
        while (p < len && s[p] >= '0' && s[p] <= '9') {
            if (e < 2147483648L) {
                e = e * 10 + (s[p] - '0');
                if (e > 2147483648L) e = 2147483648L;
            }
            p++;
        }
        expv = eneg ? -e : e;
    }
    unsigned long total = d->intlen + fraclen;
    d->lead = 0;
    d->ndig = total;
    /* strip leading zeros across int+frac digit stream */
    while (d->lead < total) {
        unsigned long pos = d->lead;
        char c = pos < d->intlen ? d->dig[pos] : d->dig[pos + 1];
        if (c != '0') break;
        d->lead++;
    }
    d->zero = d->lead >= total;
    d->ndig = total - d->lead;
    d->exp10 = expv - (long)fraclen;
    d->inf = 0;
    if (!d->zero) {
        long adj = d->exp10 + (long)d->ndig - 1;
        if (adj > 999999999L) d->inf = 1;
        if (adj < -1147483646L) d->zero = 1;
    }
}

int cmp_number(const char *a, unsigned long alen, const char *b, unsigned long blen)
{
    struct decnum x, y;
    dec_parse(a, alen, &x);
    dec_parse(b, blen, &y);
    if (x.zero && y.zero) return 0;
    if (x.zero) return y.neg ? 1 : -1;
    if (y.zero) return x.neg ? -1 : 1;
    if (x.inf && y.inf) return x.neg == y.neg ? 0 : (x.neg ? -1 : 1);
    if (x.inf) return x.neg ? -1 : 1;
    if (y.inf) return y.neg ? 1 : -1;
    if (x.neg != y.neg) return x.neg ? -1 : 1;
    long ax = x.exp10 + (long)x.ndig;
    long ay = y.exp10 + (long)y.ndig;
    int mag = 0;
    if (ax != ay) {
        mag = ax < ay ? -1 : 1;
    } else {
        unsigned long n = x.ndig > y.ndig ? x.ndig : y.ndig;
        for (unsigned long k = 0; k < n; k++) {
            int dx = k < x.ndig ? dec_digit_at(&x, k) : 0;
            int dy = k < y.ndig ? dec_digit_at(&y, k) : 0;
            if (dx != dy) { mag = dx < dy ? -1 : 1; break; }
        }
    }
    return x.neg ? -mag : mag;
}

/* ---- Segment 1 numeric layer (53354): f64 values travel as u64 bit
 * patterns; all double arithmetic lives here so both backends agree.
 * The asm backend miscompiles SLA f64 casts and f64 store/load
 * (probe RESULT-SAJQ-F64PROBE-53354.md), so SLA never touches f64. */
#include <math.h>
#include <float.h>
#include <stdint.h>

static double bits_to_double(unsigned long bits)
{
    double x;
    uint64_t u = (uint64_t)bits;
    memcpy(&x, &u, sizeof(x));
    return x;
}

static unsigned long double_to_bits(double x)
{
    uint64_t u;
    memcpy(&u, &x, sizeof(u));
    return (unsigned long)u;
}

/* Parse a validated JSON number token to f64 bits. */
unsigned long num_parse(const char *src, unsigned long len)
{
    /* muse 58979: integer fast path. Tokens reaching here are
     * validated JSON numbers; a sign plus 1..15 digits converts
     * exactly through unsigned accumulation (15 digits < 2^53),
     * bit-identical to strtod. Everything else falls through. */
    if (len >= 1 && len <= 16) {
        unsigned long i = 0;
        int neg = 0;
        if (src[0] == '-') { neg = 1; i = 1; }
        if (i < len && len - i <= 15) {
            unsigned long long v = 0;
            int ok = 1;
            for (; i < len; i++) {
                if (src[i] < '0' || src[i] > '9') { ok = 0; break; }
                v = v * 10 + (unsigned long long)(src[i] - '0');
            }
            if (ok) {
                double d = (double)v;
                return double_to_bits(neg ? -d : d);
            }
        }
    }
    /* muse 59199: decimal fast path. Grammar: -?digits(.digits)?
     * ([eE][+-]?digits)? with at most 15 significant digits and
     * a decimal exponent in [-22, 22]. The mantissa (< 2^53) and
     * the power of ten are both exact doubles, so one IEEE
     * multiply/divide is correctly rounded, bit-identical to
     * strtod. Anything outside falls through to strtod. */
    {
        unsigned long i = 0;
        int neg = 0;
        if (i < len && src[i] == '-') { neg = 1; i++; }
        unsigned long long mant = 0;
        int sig = 0;
        long frac_digits = 0;
        int seen_dot = 0;
        int ok = 1;
        int any_digit = 0;
        for (; i < len; i++) {
            char c = src[i];
            if (c >= '0' && c <= '9') {
                any_digit = 1;
                if (mant != 0 || c != '0') sig++;
                if (sig > 15) { ok = 0; break; }
                mant = mant * 10 + (unsigned long long)(c - '0');
                if (seen_dot) frac_digits++;
            } else if (c == '.' && !seen_dot) {
                seen_dot = 1;
            } else {
                break;
            }
        }
        long exp10 = -frac_digits;
        if (ok && any_digit && i < len && (src[i] == 'e' || src[i] == 'E')) {
            i++;
            int eneg = 0;
            if (i < len && (src[i] == '+' || src[i] == '-')) { eneg = src[i] == '-'; i++; }
            long e = 0;
            int edig = 0;
            for (; i < len; i++) {
                char c = src[i];
                if (c < '0' || c > '9') { ok = 0; break; }
                edig++;
                e = e * 10 + (c - '0');
                if (e > 1000) { ok = 0; break; }
            }
            if (!edig) ok = 0;
            exp10 += eneg ? -e : e;
        }
        if (ok && any_digit && i == len && exp10 >= -22 && exp10 <= 22) {
            static const double pow10tab[23] = {
                1e0, 1e1, 1e2, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9,
                1e10, 1e11, 1e12, 1e13, 1e14, 1e15, 1e16, 1e17,
                1e18, 1e19, 1e20, 1e21, 1e22
            };
            double d = (double)mant;
            if (exp10 >= 0) d = d * pow10tab[exp10];
            else d = d / pow10tab[-exp10];
            return double_to_bits(neg ? -d : d);
        }
    }
    char buf[160];
    if (len < sizeof(buf)) {
        memcpy(buf, src, len); buf[len] = '\0';
        return double_to_bits(strtod(buf, NULL));
    }
    char *big = (char *)malloc(len + 1);
    if (!big) return double_to_bits(0.0);
    memcpy(big, src, len); big[len] = '\0';
    double v = strtod(big, NULL);
    free(big);
    return double_to_bits(v);
}

/* Format f64 bits as a jq-style JSON number into dst (>= 64 bytes).
 * Returns length, or -1 for non-finite values (caller maps per GT). */
int num_fmt(unsigned long bits, char *dst)
{
    double x = bits_to_double(bits);
    if (isnan(x)) return -1;
    if (isinf(x)) x = x > 0 ? DBL_MAX : -DBL_MAX;
    int n = 0;
    if (signbit(x)) {
        dst[n++] = '-';
        x = -x;
    }
    if (x == 0) { dst[n++] = '0'; dst[n] = '\0'; return n; }
    char tmp[64];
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

/* op: 0 add, 1 sub, 2 mul, 3 div. Division by zero is pre-checked by
 * the caller (runtime error); here it yields 0 defensively. */
unsigned long num_binop(int op, unsigned long abits, unsigned long bbits)
{
    double a = bits_to_double(abits);
    double b = bits_to_double(bbits);
    double r = 0;
    if (op == 0) r = a + b;
    else if (op == 1) r = a - b;
    else if (op == 2) r = a * b;
    else if (op == 3) { if (b == 0) return double_to_bits(0); r = a / b; }
    return double_to_bits(r);
}

int num_cmp(unsigned long abits, unsigned long bbits)
{
    double a = bits_to_double(abits);
    double b = bits_to_double(bbits);
    if (isnan(a) && isnan(b)) return 0;
    if (isnan(a)) return -1;
    if (isnan(b)) return 1;
    if (a < b) return -1;
    if (a > b) return 1;
    return 0;
}

static long long double_to_i64_clamped(double x)
{
    if (!(x == x)) return 0;
    if (x >= 9223372036854775808.0) return 9223372036854775807LL;
    if (x <= -9223372036854775809.0) return (-9223372036854775807LL - 1);
    return (long long)x;
}

long long num_to_i64(unsigned long bits)
{
    return double_to_i64_clamped(bits_to_double(bits));
}

unsigned long num_from_i64(long long v)
{
    return double_to_bits((double)v);
}

/* op: 0 floor, 1 ceil, 2 round (half away from zero, C round). */
unsigned long num_unop(int op, unsigned long bits)
{
    double x = bits_to_double(bits);
    double r = x;
    if (op == 0) r = floor(x);
    else if (op == 1) r = ceil(x);
    else if (op == 2) r = round(x);
    return double_to_bits(r);
}

/* jq % : integer modulo on int64-truncated operands. Caller pre-checks
 * a zero divisor (runtime error); LLONG_MIN % -1 is guarded. */
unsigned long num_mod(unsigned long abits, unsigned long bbits)
{
    if (isnan(bits_to_double(abits)) || isnan(bits_to_double(bbits)))
        return double_to_bits(NAN);
    long long a = double_to_i64_clamped(bits_to_double(abits));
    long long b = double_to_i64_clamped(bits_to_double(bbits));
    if (b == 0) return double_to_bits(0);
    if (a == (-9223372036854775807LL - 1) && b == -1) return double_to_bits(0);
    return double_to_bits((double)(a % b));
}

#include "rx_engine.c"

static const char sajq_help_text[] =
    "bjq - a streaming JSON query tool\n"
    "\n"
    "Usage: bjq [options] [--] FILTER [FILE...]\n"
    "\n"
    "Options:\n"
    "  -c, --compact-output  one line per value\n"
    "  -r, --raw-output      write strings without their quotes\n"
    "      --raw-output0     write strings without quotes, NUL after each value\n"
    "  -j, --join-output     raw strings, no newline after each value\n"
    "  -S, --sort-keys       write objects' keys in sorted order\n"
    "  -s, --slurp           read the whole input as one array\n"
    "  -R, --raw-input       read each line of input as a string\n"
    "  -n, --null-input      run the filter once with null as its input\n"
    "  -e, --exit-status     the exit code says whether the last value was truthy\n"
    "  -M, --monochrome-output  never colorize output (bjq never does)\n"
    "      --unbuffered      flush after every value\n"
    "  -f, --from-file F     read the filter from a file\n"
    "      --arg N V         bind the string VALUE to NAME\n"
    "      --argjson N V     bind the JSON value VALUE to NAME\n"
    "      --slurpfile N F   bind the JSON values of file F as an array to NAME\n"
    "      --rawfile N F     bind the whole text of file F to NAME\n"
    "      --args            read the remaining arguments as strings (ARGS.positional)\n"
    "      --jsonargs        read the remaining arguments as JSON texts (ARGS.positional)\n"
    "      --self-update     replace this binary with the newest published release\n"
    "  -h, --help            this text\n"
    "  -V, --version         the version\n"
    "\n"
    "With no FILE, or when FILE is -, read standard input (use -- - for a literal -).\n";

const char *help_text_ptr(void) { return sajq_help_text; }
const char *version_text_ptr(void) { return "bjq 0.1.1\n"; }
const char *args_key_ptr(void) { return "ARGS"; }
const char *positional_key_ptr(void) { return "positional"; }
const char *named_key_ptr(void) { return "named"; }
const char *from_file_prefix_ptr(void) { return "--from-file="; }
const char *dot_text_ptr(void) { return "."; }
const char *dash_text_ptr(void) { return "-"; }
