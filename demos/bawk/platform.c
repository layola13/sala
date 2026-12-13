/* Platform shim for saawk: process entry, file/pipe IO, environment,
 * and IEEE double primitives. All AWK language logic lives in saawk.sla. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <errno.h>
#include <time.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <fcntl.h>
#include <unistd.h>

extern char **environ;
extern int sla__saawk_run(int argc, char **argv);

int main(int argc, char **argv)
{
    struct rlimit rl;
    if (getrlimit(RLIMIT_STACK, &rl) == 0) {
        rlim_t want = 256 * 1024 * 1024;
        if (rl.rlim_cur < want) {
            rl.rlim_cur = want;
            if (rl.rlim_max != RLIM_INFINITY && rl.rlim_cur > rl.rlim_max) rl.rlim_cur = rl.rlim_max;
            setrlimit(RLIMIT_STACK, &rl);
        }
    }
    return sla__saawk_run(argc, argv);
}

char *arg_at(char **argv, unsigned long index) { return argv[index]; }
FILE *standard_output(void) { return stdout; }
FILE *standard_input(void) { return stdin; }
void *null_pointer(void) { return NULL; }
void out_init(void) { setvbuf(stdout, NULL, _IONBF, 0); }

void err_write(const char *buf, unsigned long len)
{
    fwrite(buf, 1, len, stderr);
    fflush(stderr);
}

static void fill_err(char *errbuf, unsigned long errcap, int e)
{
    const char *s = strerror(e);
    unsigned long n = strlen(s);
    if (n >= errcap) n = errcap - 1;
    memcpy(errbuf, s, n);
    errbuf[n] = 0;
}

FILE *file_open_read(const char *path, char *errbuf, unsigned long errcap)
{
    FILE *f = fopen(path, "rb");
    if (!f) fill_err(errbuf, errcap, errno);
    return f;
}

FILE *file_open_write(const char *path, unsigned long append, char *errbuf, unsigned long errcap)
{
    struct stat st;
    if (stat(path, &st) == 0 && S_ISDIR(st.st_mode)) {
        fill_err(errbuf, errcap, EISDIR);
        return NULL;
    }
    FILE *f = fopen(path, append ? "ab" : "wb");
    if (!f) fill_err(errbuf, errcap, errno);
    return f;
}

static FILE *pipe_files[256];
static pid_t pipe_pids[256];
static int pipe_n = 0;

static FILE *spawn_pipe(const char *cmd, int reading)
{
    int fds[2];
    if (pipe(fds) < 0) return NULL;
    pid_t pid = fork();
    if (pid < 0) { close(fds[0]); close(fds[1]); return NULL; }
    if (pid == 0) {
        if (reading) {
            dup2(fds[1], 1);
            int dn = open("/dev/null", O_RDONLY);
            if (dn >= 0) dup2(dn, 0);
        } else {
            dup2(fds[0], 0);
        }
        close(fds[0]);
        close(fds[1]);
        execl("/bin/sh", "/bin/sh", "-c", cmd, (char *)NULL);
        _exit(127);
    }
    close(reading ? fds[1] : fds[0]);
    FILE *f = fdopen(reading ? fds[0] : fds[1], reading ? "r" : "w");
    if (!f) { close(reading ? fds[0] : fds[1]); return NULL; }
    if (pipe_n < 256) { pipe_files[pipe_n] = f; pipe_pids[pipe_n] = pid; pipe_n++; }
    return f;
}

FILE *pipe_open_read(const char *cmd) { return spawn_pipe(cmd, 1); }
FILE *pipe_open_write(const char *cmd) { return spawn_pipe(cmd, 0); }

char *file_read_all(FILE *file, unsigned long *size_out)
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

long file_read_chunk(FILE *file, char *buf, unsigned long cap)
{
    size_t got = fread(buf, 1, cap, file);
    if (got == 0 && ferror(file)) return -1;
    return (long)got;
}

char *file_read_all_cap(FILE *file, unsigned long cap, unsigned long *size_out, unsigned long *over_out)
{
    size_t c2 = 65536;
    size_t len = 0;
    char *buf = malloc(c2);
    if (!buf) return NULL;
    *over_out = 0;
    for (;;) {
        if (len == c2) {
            c2 *= 2;
            char *bigger = realloc(buf, c2);
            if (!bigger) { free(buf); return NULL; }
            buf = bigger;
        }
        size_t got = fread(buf + len, 1, c2 - len, file);
        len += got;
        if (len > cap) { *over_out = 1; *size_out = len; return buf; }
        if (got == 0) break;
    }
    if (ferror(file)) { free(buf); return NULL; }
    *size_out = len;
    return buf;
}

unsigned long file_write(FILE *file, const char *buf, unsigned long len)
{
    return fwrite(buf, 1, len, file);
}

int file_flush(FILE *file) { return fflush(file); }
int file_close(FILE *file) { return fclose(file); }

static long decode_status(int st)
{
    if (st == -1) return -1;
    if (WIFEXITED(st)) return WEXITSTATUS(st);
    if (WIFSIGNALED(st)) return 128 + WTERMSIG(st);
    return -1;
}

long pipe_close(FILE *file)
{
    pid_t pid = -1;
    int i;
    for (i = 0; i < pipe_n; i++) {
        if (pipe_files[i] == file) {
            pid = pipe_pids[i];
            pipe_n--;
            pipe_files[i] = pipe_files[pipe_n];
            pipe_pids[i] = pipe_pids[pipe_n];
            break;
        }
    }
    fclose(file);
    if (pid < 0) return -1;
    int st;
    while (waitpid(pid, &st, 0) < 0) {
        if (errno != EINTR) return -1;
    }
    return decode_status(st);
}

long system_run(const char *cmd)
{
    fflush(stdout);
    pid_t pid = fork();
    if (pid < 0) return -1;
    if (pid == 0) {
        int dn = open("/dev/null", O_RDONLY);
        if (dn >= 0) dup2(dn, 0);
        execl("/bin/sh", "/bin/sh", "-c", cmd, (char *)NULL);
        _exit(127);
    }
    int st;
    while (waitpid(pid, &st, 0) < 0) {
        if (errno != EINTR) return -1;
    }
    return decode_status(st);
}

long env_get(const char *name, unsigned long namelen, char *dst, unsigned long cap)
{
    char tmp[1024];
    if (namelen >= sizeof(tmp)) return -1;
    memcpy(tmp, name, namelen);
    tmp[namelen] = 0;
    const char *v = getenv(tmp);
    if (!v) return -1;
    unsigned long n = strlen(v);
    if (n >= cap) n = cap - 1;
    memcpy(dst, v, n);
    dst[n] = 0;
    return (long)n;
}

unsigned long env_count(void)
{
    unsigned long n = 0;
    while (environ[n]) n++;
    return n;
}

long env_entry(unsigned long idx, char *dst, unsigned long cap)
{
    const char *v = environ[idx];
    if (!v) return -1;
    unsigned long n = strlen(v);
    if (n >= cap) n = cap - 1;
    memcpy(dst, v, n);
    dst[n] = 0;
    return (long)n;
}

long time_seconds(void) { return (long)time(NULL); }

/* ---- double primitives (bit patterns in u64) ---- */
static double tod(unsigned long b) { double d; memcpy(&d, &b, 8); return d; }
static unsigned long fromd(double d) { unsigned long b; memcpy(&b, &d, 8); return b; }

unsigned long d_add(unsigned long a, unsigned long b) { return fromd(tod(a) + tod(b)); }
unsigned long d_sub(unsigned long a, unsigned long b) { return fromd(tod(a) - tod(b)); }
unsigned long d_mul(unsigned long a, unsigned long b) { return fromd(tod(a) * tod(b)); }
unsigned long d_div(unsigned long a, unsigned long b) { return fromd(tod(a) / tod(b)); }
unsigned long d_mod(unsigned long a, unsigned long b) { return fromd(fmod(tod(a), tod(b))); }
unsigned long d_pow(unsigned long a, unsigned long b) { return fromd(pow(tod(a), tod(b))); }
unsigned long d_sqrt(unsigned long a) { return fromd(sqrt(tod(a))); }
unsigned long d_exp(unsigned long a) { return fromd(exp(tod(a))); }
unsigned long d_log(unsigned long a) { return fromd(log(tod(a))); }
unsigned long d_sin(unsigned long a) { return fromd(sin(tod(a))); }
unsigned long d_cos(unsigned long a) { return fromd(cos(tod(a))); }
unsigned long d_atan2(unsigned long a, unsigned long b) { return fromd(atan2(tod(a), tod(b))); }
unsigned long d_trunc(unsigned long a) { return fromd(trunc(tod(a))); }
unsigned long d_neg(unsigned long a) { return fromd(-tod(a)); }

long d_cmp(unsigned long a, unsigned long b)
{
    double x = tod(a), y = tod(b);
    if (isnan(x) || isnan(y)) return 2;
    if (x < y) return -1;
    if (x > y) return 1;
    return 0;
}

int d_is_nan(unsigned long a) { return isnan(tod(a)) ? 1 : 0; }
int d_is_inf(unsigned long a) { return isinf(tod(a)) ? 1 : 0; }
int d_sign(unsigned long a) { return signbit(tod(a)) ? 1 : 0; }
int d_is_int(unsigned long a)
{
    double x = tod(a);
    return (isfinite(x) && trunc(x) == x) ? 1 : 0;
}

long d_to_i64(unsigned long a)
{
    double x = tod(a);
    if (isnan(x)) return 0;
    if (x >= 9223372036854775808.0) return 9223372036854775807L;
    if (x <= -9223372036854775809.0) return -9223372036854775807L - 1;
    return (long)x;
}

unsigned long d_from_i64(long v) { return fromd((double)v); }
unsigned long d_from_u64(unsigned long v) { return fromd((double)v); }

unsigned long d_strtod(const char *buf, unsigned long len)
{
    char tmp[512];
    if (len >= sizeof(tmp)) len = sizeof(tmp) - 1;
    memcpy(tmp, buf, len);
    tmp[len] = 0;
    return fromd(strtod(tmp, NULL));
}

unsigned long d_to_u64(unsigned long a)
{
    double x = tod(a);
    if (isnan(x)) return 0;
    if (x >= 18446744073709551616.0) return 18446744073709551615UL;
    if (x <= -9223372036854775809.0) return 0;
    if (x >= 0) return (unsigned long)x;
    return (unsigned long)(long)x;
}

unsigned long d_fmt_int(unsigned long a, char *dst)
{
    double x = tod(a);
    int n = snprintf(dst, 512, "%.30g", x);
    return n < 0 ? 0 : (unsigned long)n;
}

static unsigned long long to_ull(double x)
{
    if (isnan(x)) return 0;
    if (x >= 18446744073709551616.0) return 18446744073709551615ULL;
    if (x <= -9223372036854775809.0) return 0;
    if (x >= 0) return (unsigned long long)x;
    return (unsigned long long)(long long)x;
}

static int c_byte(double x)
{
    if (!isfinite(x)) return 0;
    return (int)(to_ull(x) & 255ULL);
}

unsigned long d_fmt_spec(const char *spec, unsigned long speclen, unsigned long a, char *dst, unsigned long cap)
{
    char fmt[128];
    if (speclen >= sizeof(fmt)) speclen = sizeof(fmt) - 1;
    memcpy(fmt, spec, speclen);
    fmt[speclen] = 0;
    double x = tod(a);
    char conv = speclen ? fmt[speclen - 1] : 0;
    int n;
    if (conv == 'd' || conv == 'i') {
        char f2[160];
        unsigned long m = speclen - 1;
        double t = trunc(x);
        memcpy(f2, fmt, m);
        f2[m] = 'l'; f2[m + 1] = 'l'; f2[m + 3] = 0;
        if (!isfinite(t)) {
            f2[m + 2] = conv;
            n = snprintf(dst, cap, f2, 0LL);
        } else if (t >= 18446744073709551616.0) {
            f2[m + 2] = conv;
            n = snprintf(dst, cap, f2, 9223372036854775807LL);
        } else if (t <= -9223372036854775809.0) {
            f2[m + 2] = conv;
            n = snprintf(dst, cap, f2, -9223372036854775807LL - 1);
        } else if (t >= 9223372036854775808.0) {
            f2[m + 2] = 'u';
            n = snprintf(dst, cap, f2, (unsigned long long)t);
        } else {
            f2[m + 2] = conv;
            n = snprintf(dst, cap, f2, (long long)t);
        }
    } else if (conv == 'u' || conv == 'o' || conv == 'x' || conv == 'X') {
        char f2[160];
        unsigned long m = speclen - 1;
        memcpy(f2, fmt, m);
        f2[m] = 'l'; f2[m + 1] = 'l'; f2[m + 2] = conv; f2[m + 3] = 0;
        n = snprintf(dst, cap, f2, to_ull(x));
    } else if (conv == 'c') {
        n = snprintf(dst, cap, fmt, c_byte(x));
    } else if (conv == '%') {
        n = snprintf(dst, cap, fmt);
    } else {
        if (isnan(x)) x = NAN;
        n = snprintf(dst, cap, fmt, x);
    }
    if (n < 0) return 0;
    if ((unsigned long)n >= cap) n = (int)cap - 1;
    return (unsigned long)n;
}

unsigned long pf_one(const char *spec, unsigned long speclen, unsigned long kind, unsigned long a, const char *sbuf, unsigned long slen, char *dst, unsigned long cap)
{
    char fmt[128];
    if (speclen >= sizeof(fmt)) speclen = sizeof(fmt) - 1;
    memcpy(fmt, spec, speclen);
    fmt[speclen] = 0;
    char conv = speclen ? fmt[speclen - 1] : 0;
    int n;
    if (conv == 's') {
        char *tmp = malloc(slen + 1);
        if (!tmp) return 0;
        memcpy(tmp, sbuf, slen);
        tmp[slen] = 0;
        n = snprintf(dst, cap, fmt, tmp);
        free(tmp);
    } else if (conv == 'c') {
        int ch;
        if (kind == 1) ch = slen ? (unsigned char)sbuf[0] : 0;
        else ch = (int)d_to_i64(a);
        n = snprintf(dst, cap, fmt, ch);
    } else if (conv == '%') {
        n = snprintf(dst, cap, fmt);
    } else {
        return d_fmt_spec(spec, speclen, a, dst, cap);
    }
    if (n < 0) return 0;
    if ((unsigned long)n >= cap) n = (int)cap - 1;
    return (unsigned long)n;
}


/* Literal text table: fixed diagnostics, keywords, and names.
 * Ids must match the constants used in saawk.sla. */
static const char *const lit_table[] = {
    "usage: bawk [-F fs] [-v var=value] [-f progfile | 'prog'] [file ...]\nPOSIX pattern scanning and processing language in pure Blood.\n  -F fs          set the field separator FS\n  -v var=value   assign value to variable var before BEGIN\n  -f progfile    read AWK program source from progfile (repeatable)\n  --posix        strict POSIX mode (disables traditional -F t and sub \\\\ extensions)\n  -safe          only read initial operands/stdin; disable other file/process I/O\n  -h, --help     show this help\n  -V, --version  show the version\n  --self-update[=X.Y.Z]  install a published release\n                         (--check reports only, --allow-downgrade permits an older X.Y.Z)\n",
    "bawk 0.1.1\n",
    "bawk: Usage: bawk [-F fs] [-v var=value] [-f progfile | 'prog'] [file ...]\n",
    "bawk: ",
    "syntax error at source line ",
    " source file ",
    ": ",
    "\n",
    "syntax error: illegal statement, bailing out",
    "syntax error: missing '}', illegal statement, bailing out",
    "syntax error: unexpected end of input, bailing out",
    "syntax error: unexpected character",
    "non-terminated string",
    "syntax error: expected '(', bailing out",
    "syntax error: expected ')', bailing out",
    "syntax error: expected ',', bailing out",
    "syntax error: expected ':', bailing out",
    "syntax error: expected ';', bailing out",
    "syntax error: expected ']', bailing out",
    "syntax error: expected '{', bailing out",
    "syntax error: expected array name after 'in', bailing out",
    "syntax error: expected array name after delete, bailing out",
    "syntax error: expected function name, bailing out",
    "syntax error: invalid assignment target",
    "syntax error: empty subscript, bailing out",
    "syntax error: expected 'in', bailing out",
    "syntax error: expected 'while', bailing out",
    "syntax error: invalid operand for ++/--",
    "illegal nested function",
    "illegal break, continue, next or nextfile from BEGIN",
    "illegal break, continue, next or nextfile from END",
    "return not in function",
    "break illegal outside of loops",
    "continue illegal outside of loops",
    "next is illegal inside a function",
    "nextfile is illegal inside a function",
    "non-terminated regular expression",
    "illegal primary in regular expression",
    "nonterminated character class",
    "syntax error in regular expression",
    "syntax error: second argument of split must be an array name",
    "syntax error: third argument of sub/gsub must be an lvalue",
    "substr expects 2 or 3 arguments",
    "atan2 requires two arguments",
    "sprintf requires at least 1 argument",
    "function expects 1 argument",
    "function has too many arguments",
    "function length has too many arguments",
    "function rand has too many arguments",
    "can't open file ",
    " (",
    ")\n",
    "no field separator\n",
    "no variable argument to -v\n",
    "no program filename\n",
    "no program given\n",
    "invalid -v option argument: ",
    "unknown option ",
    "division by zero\n",
    "division by zero in mod\n",
    "trying to access out of range field\n",
    "NF set to negative or out of range value\n",
    "can't use scalar ",
    " as an array\n",
    "can't assign to ",
    "; it's an array name. / can't read value of ",
    "; it's an array name.\n",
    "; it's an array name.",
    "can't read value of ",
    "; it's a function / can't assign to ",
    "; it's a function\n",
    " is a function, not an array\n",
    "can't pass array ",
    " as scalar parameter\n",
    "can't pass scalar value as array parameter\n",
    "can't pass scalar ",
    " as array parameter\n",
    "calling undefined function ",
    "warning: sqrt argument out of domain\n",
    "warning: log argument out of domain\n",
    "warning: exp result out of range\n",
    "warning: weird printf conversion\n",
    "bad printf format\n",
    "'$' not permitted in awk formats\n",
    "not enough args in printf\n",
    "warning: function ",
    " called with ",
    " args, uses only ",
    "safe mode: print > is unsafe\n",
    "safe mode: print >> is unsafe\n",
    "safe mode: print | is unsafe\n",
    "safe mode: system is unsafe\n",
    "safe mode: getline < file is disabled in safe mode\n",
    "safe mode: cmd | getline is unsafe\n",
    "%.6g",
    "+inf",
    "-inf",
    "+nan",
    "syntax error: builtin ",
    " requires '('",
    "syntax error: can't redefine builtin ",
    ", bailing out",
    "you can't define function ",
    " more than once",
    "function ",
    ": duplicate argument ",
    "syntax error in parameter list of ",
    " is both function name and argument name",
    " has ",
    " arguments, limit 50",
    "BEGIN", "END", "function", "func", "if", "else", "while", "do", "for",
    "in", "break", "continue", "next", "nextfile", "exit", "return",
    "delete", "print", "printf", "getline",
    "length", "substr", "index", "split", "sub", "gsub", "match", "sprintf",
    "sin", "cos", "exp", "log", "sqrt", "int", "atan2", "rand", "srand",
    "toupper", "tolower", "system", "close", "fflush",
    "NR", "FNR", "NF", "FS", "OFS", "ORS", "RS", "OFMT", "CONVFMT",
    "SUBSEP", "FILENAME", "ARGC", "ARGV", "ENVIRON", "RSTART", "RLENGTH",
    "", "--help", "--version", "--posix", "--safe", "-safe",
    "--self-update", "--self-update=", "--check", "--allow-downgrade",
    "exceeded maximum call stack depth (1024)\n",
    "I/O read error\n",
    "/dev/stdout",
    "/dev/stderr",
    "syntax error: extra ), bailing out",
    "syntax error after pattern, bailing out",
    "syntax error in range rule, bailing out",
};

const char *lit(int id)
{
    if (id < 0 || id >= (int)(sizeof(lit_table) / sizeof(lit_table[0]))) return "";
    return lit_table[id];
}
