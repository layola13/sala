/* Minimal C platform shim for safd: process entry, directory/stat
 * primitives, child execution, clock and literal strings. All search
 * logic (pattern engines, ignore rules, filtering, output) lives in
 * safd.sla. */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dirent.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdatomic.h>

extern int sla__safd_run(int argc, char **argv);
extern int sla__safd_worker(void *ctx);

int main(int argc, char **argv)
{
    return sla__safd_run(argc, argv);
}

char *arg_at(char **argv, unsigned long index) { return argv[index]; }
FILE *standard_output(void) { return stdout; }
void *null_pointer(void) { return NULL; }
void *resize_buffer(void *buf, unsigned long size) { return realloc(buf, size); }

void out_init(void)
{
    setvbuf(stdout, NULL, _IOFBF, 1048576);
}

void err_write(const char *buf, unsigned long len)
{
    fwrite(buf, 1, len, stderr);
}

/* Literal string table. Ids are shared with safd.sla (LIT_* constants
 * there mirror these indexes). */
static const char *const LITERALS[] = {
    "safd 0.1.0\n",                                                     /* 0 version */
    "usage: safd [OPTIONS] [PATTERN] [PATH...]\n",                      /* 1 */
    "safd: ",                                                           /* 2 */
    ": no such file or directory\n",                                    /* 3 */
    ": is not a directory\n",                                           /* 4 */
    "the pattern holds a path separator, so it can only match a whole path; add -p/--full-path\n", /* 5 */
    "regex compile error\n",                                            /* 6 */
    "glob compile error\n",                                             /* 7 */
    "bad command line\n",                                               /* 8 */
    "a value is required but none was supplied\n",                      /* 9 */
    "unexpected argument\n",                                            /* 10 */
    "invalid value\n",                                                  /* 11 */
    "not a valid date or duration\n",                                   /* 12 */
    "not a git repository\n",                                           /* 13 */
    ": could not run command\n",                                          /* 14 */
    "ls",                                                               /* 15 */
    "-l",                                                               /* 16 */
    "-h",                                                               /* 17 */
    ".fdignore",                                                        /* 18 */
    ".ignore",                                                          /* 19 */
    ".gitignore",                                                       /* 20 */
    ".git",                                                             /* 21 */
    "info/exclude",                                                     /* 22 */
    "HOME",                                                             /* 23 */
    "XDG_CONFIG_HOME",                                                  /* 24 */
    "NO_COLOR",                                                         /* 25 */
    "git/ignore",                                                       /* 26 */
    ".config/git/ignore",                                               /* 27 */
    "gitdir:",                                                          /* 28 */
    "index",                                                            /* 29 */
    "\x1b[1;32m",                                                       /* 30 color on */
    "\x1b[0m",                                                          /* 31 color off */
    "warning: path too deep, skipping\n",                               /* 32 */
    "cannot read directory\n",                                          /* 33 */
    "safd: a minimal fd-compatible file finder (Blood bfd target probe).\n"
    "usage: safd [OPTIONS] [PATTERN] [PATH...]\n"
    "  -e, --extension EXT     only entries with this extension (repeatable)\n"
    "  -t, --type TYPE         f|file, d|directory|dir, l|symlink, x|executable, e|empty,\n"
    "                          s|socket, p|pipe, b|block-device, c|char-device (repeatable)\n"
    "  -d, --max-depth N       do not descend deeper than N\n"
    "      --min-depth N       only entries at least N deep\n"
    "      --exact-depth N     only entries exactly N deep\n"
    "  -H, --hidden            include hidden entries\n"
    "  -I, --no-ignore         do not read .fdignore, .gitignore, .ignore or .git/info/exclude\n"
    "      --no-ignore-vcs     keep .ignore and .fdignore, skip .gitignore/.git/info/exclude\n"
    "  -u, --unrestricted      -H -I\n"
    "  -L, --follow            follow symbolic links\n"
    "      --no-follow         do not follow symbolic links (default)\n"
    "  -E, --exclude GLOB      skip entries matching GLOB (repeatable)\n"
    "  -C, --base-directory DIR   run the search from DIR (records print relative to it)\n"
    "      --tracked           list Git's tracked files under each PATH (reads .git/index)\n"
    "      --and PATTERN       also require PATTERN (repeatable)\n"
    "  -S, --size SPEC         only files of this size: [+|-]N[b|k|m|g|t|ki|mi|gi|ti] (repeatable)\n"
    "      --changed-within WHEN   only entries modified in the last WHEN or after a date\n"
    "      --changed-before WHEN   only entries modified before that same kind of WHEN\n"
    "  -x, --exec CMD...       run CMD once per result instead of printing it\n"
    "  -X, --exec-batch CMD... run CMD once with every result (placeholders: {}, {/}, {//}, {.}, {/.})\n"
    "  -j, --threads N         number of search threads (0 = auto, 1 = serial)\n"
    "  -1                      stop after the first result\n"
    "  -l, --list-details      list results like 'ls -l -h'\n"
    "      --max-results N     stop after N results\n"
    "      --prune             do not descend into directories that match\n"
    "      --one-file-system   do not cross filesystem boundaries\n"
    "  -F, --fixed-strings     PATTERN is a plain substring\n"
    "  -g, --glob              PATTERN is a shell glob\n"
    "  -p, --full-path         match the full absolute path\n"
    "  -i, --ignore-case       fold case (default: smart case)\n"
    "  -s, --case-sensitive    never fold case\n"
    "  -0, --print0            end each path with NUL\n"
    "  -a, --absolute-path     print absolute paths\n"
    "      --strip-cwd-prefix[=auto|always|never]  drop a leading ./ (default: auto)\n"
    "  -c, --color WHEN        never, always or auto\n"
    "  -q, --quiet             no output; stop at the first match\n"
    "      --has-results       alias for --quiet: exit 1 when nothing matched\n"
    "      --show-errors       report entries the walk could not read\n"
    "  -h, --help              this text\n"
    "  -V, --version           the version\n",                           /* 34 help */
    "unexpected argument '",                                            /* 35 */
    "' found\n",                                                        /* 36 */
    "invalid value '",                                                  /* 37 */
    "' for '",                                                          /* 38 */
    "'\n",                                                              /* 39 */
    "a value is required for '",                                        /* 40 */
    "' but none was supplied\n",                                        /* 41 */
    "conflicting options\n",                                            /* 42 */
    "exec requires a command\n",                                        /* 43 */
    "pattern error\n",                                                  /* 44 */
    ": cannot change directory\n",                                      /* 45 */
    "ignore-case",                                                      /* 46 */
    "case-sensitive",                                                   /* 47 */
    ".gitconfig",                                                       /* 48 */
    "no-follow",                                                        /* 49 */
    "max-count",                                                        /* 50 */
    "hidden",                                                           /* 51 */
    "no-ignore",                                                        /* 52 */
    "no-ignore-vcs",                                                    /* 53 */
    "follow",                                                           /* 54 */
    "full-path",                                                        /* 55 */
    "fixed-strings",                                                    /* 56 */
    "glob",                                                             /* 57 */
    "absolute-path",                                                    /* 58 */
    "print0",                                                           /* 59 */
    "quiet",                                                            /* 60 */
    "has-results",                                                      /* 61 */
    "show-errors",                                                      /* 62 */
    "list-details",                                                     /* 63 */
    "exec",                                                             /* 64 */
    "exec-batch",                                                       /* 65 */
    "prune",                                                            /* 66 */
    "one-file-system",                                                  /* 67 */
    "type",                                                             /* 68 */
    "extension",                                                        /* 69 */
    "exclude",                                                          /* 70 */
    "max-depth",                                                        /* 71 */
    "min-depth",                                                        /* 72 */
    "exact-depth",                                                      /* 73 */
    "max-results",                                                      /* 74 */
    "changed-within",                                                   /* 75 */
    "changed-before",                                                   /* 76 */
    "size",                                                             /* 77 */
    "color",                                                            /* 78 */
    "threads",                                                          /* 79 */
    "base-directory",                                                   /* 80 */
    "strip-cwd-prefix",                                                 /* 81 */
    "and",                                                              /* 82 */
    "tracked",                                                          /* 83 */
    "help",                                                             /* 84 */
    "version",                                                          /* 85 */
    "unrestricted",                                                     /* 86 */
    "ignore-case",                                                      /* 87 */
    "case-sensitive",                                                   /* 88 */
    "no-follow",                                                        /* 89 */
    "file",                                                             /* 90 */
    "directory",                                                        /* 91 */
    "dir",                                                              /* 92 */
    "symlink",                                                          /* 93 */
    "executable",                                                       /* 94 */
    "empty",                                                            /* 95 */
    "socket",                                                           /* 96 */
    "pipe",                                                             /* 97 */
    "block-device",                                                     /* 98 */
    "char-device",                                                      /* 99 */
    "always",                                                           /* 100 */
    "auto",                                                             /* 101 */
    "never",                                                            /* 102 */
    "SAFD_THREADS",                                                     /* 103 */
    "the argument '--strip-cwd-prefix' cannot be used with explicit paths\n", /* 104 */
    "the argument '--exec' cannot be used with '--quiet' or '--max-results'\n", /* 105 */
    "bad command line; try `safd -h`\n",                                /* 106 */
    "' is not a valid date or duration\n",                              /* 107 */
    "--base-directory '",                                               /* 108 */
    "'",                                                                /* 109 */
    "error: unexpected argument '",                                     /* 110 */
    "' found\n\n  tip: to pass '",                                    /* 111 */
    "' as a value, use '-- ",                                          /* 112 */
    "'\n\nUsage: safd [OPTIONS] [PATTERN] [ROOTS]...\n\nFor more information, try '--help'.\n\n", /* 113 */
    "' found\n\n  tip: a similar argument exists: '--",               /* 114 */
    "error: invalid value '",                                           /* 115 */
    "' for '--",                                                       /* 116 */
    "': expected true or false\n\nUsage: safd [OPTIONS] [PATTERN] [ROOTS]...\n\nFor more information, try '--help'.\n\n", /* 117 */
    " <depth>': expected a number\n\nUsage: safd [OPTIONS] [PATTERN] [ROOTS]...\n\nFor more information, try '--help'.\n\n", /* 118 */
    " <num>': expected a number\n\nUsage: safd [OPTIONS] [PATTERN] [ROOTS]...\n\nFor more information, try '--help'.\n\n", /* 119 */
    " <count>': expected a number\n\nUsage: safd [OPTIONS] [PATTERN] [ROOTS]...\n\nFor more information, try '--help'.\n\n", /* 120 */
    " <COLOR>': expected one of: never, always, auto\n\nUsage: safd [OPTIONS] [PATTERN] [ROOTS]...\n\nFor more information, try '--help'.\n\n", /* 121 */
    "invalid value '",                                                  /* 122 */
    "' for '--",                                                       /* 123 */
    "error: unexpected value '",                                        /* 124 */
    "' for '--",                                                       /* 125 */
    ": not a directory\n",                                              /* 126 */
    "' found; no more were expected\n\nUsage: safd [OPTIONS] [PATTERN] [ROOTS]...\n\nFor more information, try '--help'.\n\n", /* 127 */
    "--size <size>",                                                     /* 128 */
    "--extension <ext>",                                                 /* 129 */
    "--exclude <glob>",                                                  /* 130 */
    "true",                                                              /* 131 */
    "false",                                                             /* 132 */
    "--",                                                                /* 133 */
    "the argument '--list-details' cannot be used with '--exec'\n", /* 134 */
    "could not run '",                                                   /* 135 */
    "': ",                                                               /* 136 */
    "could not run a command: ",                                         /* 137 */
    "no such file or directory\n",                                      /* 138 */
    "permission denied\n",                                              /* 139 */
    "not a directory\n",                                                /* 140 */
    "too many levels of symbolic links\n",                              /* 141 */
    "os error ",                                                         /* 142 */
    "\n",                                                               /* 143 */
    "",                                                                  /* 144 */
    "",                                                                  /* 145 */
    "",                                                                  /* 146 */
    "",                                                                  /* 147 */
    "",                                                                  /* 148 */
    "",                                                                  /* 149 */
    "regex: ",                                                           /* 150 */
    " (bytes ",                                                          /* 151 */
    "..",                                                                /* 152 */
    ")\n",                                                              /* 153 */
    "a path, pattern, or ignore file is not UTF-8\n",                    /* 154 */
    "",                                                                  /* 155 */
    "",                                                                  /* 156 */
    "",                                                                  /* 157 */
    "",                                                                  /* 158 */
    "",                                                                  /* 159 */
    "an unclosed character class",                                       /* 160 */
    "an unknown escape",                                                 /* 161 */
    "a group needs `)`",                                                 /* 162 */
    "an unmatched `)`",                                                  /* 163 */
    "a class range needs one scalar on each side, in order",             /* 164 */
    "a repetition has nothing before it to repeat",                      /* 165 */
    "a repetition bound has nothing before it to repeat",                /* 166 */
    "a repetition bound ends before it starts",                          /* 167 */
    "a repetition bound needs `}`",                                      /* 168 */
    "a repetition bound needs a number",                                 /* 169 */
    "`(?=...)` is refused; only `(?!X)` with one symbol",                /* 170 */
    "lookbehind is refused",                                             /* 171 */
    "only `i`, `m`, `s`, `u`, `x` and `U` are flags here",               /* 172 */
    "an unknown group prefix is refused",                                /* 173 */
    "only `(?P<name>...)` is supported here",                            /* 174 */
    "a property needs `}`",                                              /* 175 */
    "an assertion may name one class or scalar, no more",                /* 176 */
    "a repetition is unrolled and may span at most 1024",                /* 177 */
    "hex escape needs more hexadecimal digits",                          /* 178 */
    "hex escape contains a non-hex character",                           /* 179 */
    "hex escape names a scalar past U+10FFFF",                           /* 180 */
    "braced hex escape needs one or more hexadecimal digits",            /* 181 */
    "hex escape names a UTF-16 surrogate",                               /* 182 */
    "no Unicode property or script is called that",                      /* 183 */
    "unknown POSIX character class",                                     /* 184 */
    "this escape is refused; only classes, `$` and `(?!X)` are read",    /* 185 */
    "dangling flag negation `-`",                                        /* 186 */
    "a capture group name may not be empty",                             /* 187 */
    "a capture group name must match [A-Za-z_][A-Za-z0-9_]*",           /* 188 */
    "a capture group name needs `>`",                                    /* 189 */
    "duplicate capture group name",                                      /* 190 */
    "the pattern exceeds the 16384 node budget",                         /* 191 */
    "the pattern needs more than 16384 NFA nodes",                       /* 192 */
    "the pattern asks for more compile work than the budget allows",     /* 193 */
    "Unicode property escape is not allowed under `(?-u)`",              /* 194 */
    "a property is a single letter or `{name}`",                         /* 195 */
    "flag negation `-` may appear only once",                            /* 196 */
    "alphabetic",                                                        /* 197 */
};

const char *lit(int id)
{
    if (id < 0 || id >= (int)(sizeof(LITERALS) / sizeof(LITERALS[0]))) return "";
    return LITERALS[id];
}

void *dir_open(const char *path)
{
    return opendir(path);
}

/* Returns name length (>=0) for an entry, -1 at end of directory,
 * -2 on error. dtype_out receives the raw d_type. Names longer than
 * cap-1 are truncated (cap is 4096, above NAME_MAX). */
long dir_next(void *dir, char *buf, unsigned long cap, unsigned long *dtype_out)
{
    struct dirent *ent;
    errno = 0;
    ent = readdir((DIR *)dir);
    if (!ent) {
        return errno ? -2 : -1;
    }
    size_t n = strlen(ent->d_name);
    if (n >= cap) n = cap - 1;
    memcpy(buf, ent->d_name, n);
    buf[n] = '\0';
    *dtype_out = (unsigned long)ent->d_type;
    return (long)n;
}

void dir_close(void *dir)
{
    closedir((DIR *)dir);
}

static int fill_stat(const struct stat *st, unsigned long *out)
{
    out[0] = (unsigned long)st->st_mode;
    out[1] = (unsigned long)st->st_size;
    out[2] = (unsigned long)(long long)st->st_mtim.tv_sec;
    out[3] = (unsigned long)st->st_mtim.tv_nsec;
    out[4] = (unsigned long)st->st_dev;
    out[5] = (unsigned long)st->st_ino;
    out[6] = (unsigned long)st->st_nlink;
    out[7] = 0;
    return 0;
}

int lstat_info(const char *path, unsigned long *out)
{
    struct stat st;
    if (lstat(path, &st) != 0) return -1;
    return fill_stat(&st, out);
}

int stat_info(const char *path, unsigned long *out)
{
    struct stat st;
    if (stat(path, &st) != 0) return -1;
    return fill_stat(&st, out);
}

char *read_file(const char *path, unsigned long *size_out)
{
    FILE *file = fopen(path, "rb");
    if (!file) return NULL;
    size_t cap = 65536;
    size_t len = 0;
    char *buf = malloc(cap);
    if (!buf) { fclose(file); return NULL; }
    for (;;) {
        if (len == cap) {
            cap *= 2;
            char *bigger = realloc(buf, cap);
            if (!bigger) { free(buf); fclose(file); return NULL; }
            buf = bigger;
        }
        size_t got = fread(buf + len, 1, cap - len, file);
        len += got;
        if (got == 0) break;
    }
    int bad = ferror(file);
    fclose(file);
    if (bad) { free(buf); return NULL; }
    *size_out = len;
    return buf;
}

void now_parts(unsigned long *out)
{
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    out[0] = (unsigned long)(long long)ts.tv_sec;
    out[1] = (unsigned long)ts.tv_nsec;
}

long getcwd_into(char *buf, unsigned long cap)
{
    if (!getcwd(buf, cap)) return -1;
    return (long)strlen(buf);
}

int chdir_into(const char *path)
{
    return chdir(path) == 0 ? 0 : -1;
}

int isatty_out(void)
{
    return isatty(STDOUT_FILENO) ? 1 : 0;
}

long getenv_into(const char *name, char *buf, unsigned long cap)
{
    const char *v = getenv(name);
    if (!v) return -1;
    size_t n = strlen(v);
    if (n >= cap) n = cap - 1;
    memcpy(buf, v, n);
    buf[n] = '\0';
    return (long)n;
}

/* Run argv[0..count) with child stdout routed through a pipe (so the
 * child never sees a tty on stdout), copying pipe output to our
 * stdout. Returns the child exit status (0..255), 128+signal, or -1
 * on spawn failure with *spawn_errno set. */
int run_cmd(char **argv, unsigned long count, unsigned long *spawn_errno)
{
    (void)count;
    fflush(stdout);
    int outpipe[2];
    int errpipe[2];
    if (pipe(outpipe) != 0) { *spawn_errno = (unsigned long)errno; return -1; }
    if (pipe2(errpipe, O_CLOEXEC) != 0) {
        *spawn_errno = (unsigned long)errno;
        close(outpipe[0]); close(outpipe[1]);
        return -1;
    }
    pid_t pid = fork();
    if (pid < 0) {
        *spawn_errno = (unsigned long)errno;
        close(outpipe[0]); close(outpipe[1]); close(errpipe[0]); close(errpipe[1]);
        return -1;
    }
    if (pid == 0) {
        close(outpipe[0]);
        close(errpipe[0]);
        dup2(outpipe[1], STDOUT_FILENO);
        close(outpipe[1]);
        /* Manual PATH search + execv: glibc execvp would retry ENOEXEC
         * through /bin/sh, which the reference does not do. */
        const char *cmd = argv[0];
        int e = ENOENT;
        if (cmd[0] == '\0') {
            e = ENOENT;
        } else if (strchr(cmd, '/') != NULL) {
            execv(cmd, argv);
            e = errno;
        } else {
            const char *path = getenv("PATH");
            if (!path) path = "/bin:/usr/bin";
            int saw_eacces = 0;
            const char *p = path;
            for (;;) {
                const char *colon = strchr(p, ':');
                size_t dlen = colon ? (size_t)(colon - p) : strlen(p);
                char cand[4096];
                size_t clen = strlen(cmd);
                if (dlen == 0) {
                    if (clen + 1 < sizeof(cand)) {
                        memcpy(cand, cmd, clen + 1);
                        execv(cand, argv);
                        if (errno == EACCES) saw_eacces = 1;
                        else if (errno != ENOENT && errno != ENOTDIR) { e = errno; break; }
                    }
                } else if (dlen + 1 + clen + 1 < sizeof(cand)) {
                    memcpy(cand, p, dlen);
                    cand[dlen] = '/';
                    memcpy(cand + dlen + 1, cmd, clen + 1);
                    execv(cand, argv);
                    if (errno == EACCES) saw_eacces = 1;
                    else if (errno != ENOENT && errno != ENOTDIR) { e = errno; break; }
                }
                if (!colon) break;
                p = colon + 1;
            }
            if (e == ENOENT && saw_eacces) e = EACCES;
        }
        ssize_t w = write(errpipe[1], &e, sizeof(e));
        (void)w;
        _exit(127);
    }
    close(outpipe[1]);
    close(errpipe[1]);
    int child_errno = 0;
    ssize_t got = read(errpipe[0], &child_errno, sizeof(child_errno));
    close(errpipe[0]);
    char buf[8192];
    for (;;) {
        ssize_t r = read(outpipe[0], buf, sizeof(buf));
        if (r < 0) {
            if (errno == EINTR) continue;
            break;
        }
        if (r == 0) break;
        fwrite(buf, 1, (size_t)r, stdout);
    }
    close(outpipe[0]);
    int status = 0;
    while (waitpid(pid, &status, 0) < 0) {
        if (errno != EINTR) break;
    }
    if (got == (ssize_t)sizeof(child_errno) && child_errno != 0) {
        *spawn_errno = (unsigned long)child_errno;
        return -1;
    }
    if (WIFEXITED(status)) return WEXITSTATUS(status);
    if (WIFSIGNALED(status)) return 128 + WTERMSIG(status);
    return 1;
}

long long local_midnight_epoch(long long year, long long month, long long day)
{
    struct tm tmv;
    memset(&tmv, 0, sizeof(tmv));
    tmv.tm_year = (int)(year - 1900);
    tmv.tm_mon = (int)(month - 1);
    tmv.tm_mday = (int)day;
    tmv.tm_isdst = -1;
    return (long long)mktime(&tmv);
}

long long datetime_epoch(long long year, long long month, long long day,
                         long long hour, long long minute, long long second,
                         long long offset_sec, int has_offset)
{
    struct tm tmv;
    memset(&tmv, 0, sizeof(tmv));
    tmv.tm_year = (int)(year - 1900);
    tmv.tm_mon = (int)(month - 1);
    tmv.tm_mday = (int)day;
    tmv.tm_hour = (int)hour;
    tmv.tm_min = (int)minute;
    tmv.tm_sec = (int)second;
    tmv.tm_isdst = -1;
    if (has_offset) {
        return (long long)timegm(&tmv) - offset_sec;
    }
    return (long long)mktime(&tmv);
}

/* ---- Parallel walk primitives (segment 3) ---- */

unsigned long cpu_count(void)
{
    long n = sysconf(_SC_NPROCESSORS_ONLN);
    return n < 1 ? 1 : (unsigned long)n;
}

struct worker_box { void *ctx; };

static void *worker_main(void *arg)
{
    struct worker_box *b = (struct worker_box *)arg;
    sla__safd_worker(b->ctx);
    free(b);
    return NULL;
}

void *thread_spawn_worker(void *ctx)
{
    pthread_t *t = malloc(sizeof(pthread_t));
    struct worker_box *b = malloc(sizeof(*b));
    if (!t || !b) { free(t); free(b); return NULL; }
    b->ctx = ctx;
    if (pthread_create(t, NULL, worker_main, b) != 0) {
        free(t); free(b); return NULL;
    }
    return t;
}

void thread_join(void *h)
{
    if (h) { pthread_join(*(pthread_t *)h, NULL); free(h); }
}

void *mutex_new(void)
{
    pthread_mutex_t *m = malloc(sizeof(*m));
    if (m) pthread_mutex_init(m, NULL);
    return m;
}

void mutex_lock(void *m) { pthread_mutex_lock((pthread_mutex_t *)m); }
void mutex_unlock(void *m) { pthread_mutex_unlock((pthread_mutex_t *)m); }

void *cond_new(void)
{
    pthread_cond_t *c = malloc(sizeof(*c));
    if (c) pthread_cond_init(c, NULL);
    return c;
}

void cond_wait(void *c, void *m)
{
    pthread_cond_wait((pthread_cond_t *)c, (pthread_mutex_t *)m);
}

void cond_signal(void *c) { pthread_cond_signal((pthread_cond_t *)c); }
void cond_broadcast(void *c) { pthread_cond_broadcast((pthread_cond_t *)c); }

unsigned long atom_add(void *p, unsigned long d)
{
    return atomic_fetch_add_explicit((_Atomic unsigned long *)p, d,
                                     memory_order_relaxed);
}

unsigned long atom_load(void *p)
{
    return atomic_load_explicit((_Atomic unsigned long *)p,
                                memory_order_relaxed);
}

void atom_store(void *p, unsigned long v)
{
    atomic_store_explicit((_Atomic unsigned long *)p, v,
                          memory_order_relaxed);
}
