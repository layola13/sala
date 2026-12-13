/* Minimal C platform shim for sadu: process entry, directory/stat
 * primitives, file IO, clock and literal strings. All disk-usage
 * logic (walk, aggregation, hardlink dedup, ranking, JSON and ncdu
 * formats) lives in sadu.sla. */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dirent.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <time.h>
#include <unistd.h>
#include <errno.h>
#include <limits.h>

extern int sla__sadu_run(int argc, char **argv);

int main(int argc, char **argv)
{
    return sla__sadu_run(argc, argv);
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

/* Literal string table. Ids are shared with sadu.sla (LIT_* constants
 * there mirror these indexes). */
static const char *const LITERALS[] = {
    "sadu 0.1.0\n",                                                     /* 0 version */
    "sadu: ",                                                           /* 1 */
    ": No such file or directory\n",                                    /* 2 */
    ": Permission denied\n",                                            /* 3 */
    ": Not a directory\n",                                              /* 4 */
    ": File name too long\n",                                           /* 5 */
    ": Too many levels of symbolic links\n",                            /* 6 */
    ": cannot access\n",                                                /* 7 generic */
    "cannot access '",                                                  /* 8 */
    "': No such file or directory\n",                                   /* 9 */
    "': Permission denied\n",                                           /* 10 */
    "': Not a directory\n",                                             /* 11 */
    "': Too many levels of symbolic links\n",                            /* 12 */
    "': cannot access\n",                                               /* 13 */
    "invalid size '",                                                   /* 14 */
    "'\n",                                                              /* 15 */
    "invalid --sort value '",                                           /* 16 */
    "'; expected size, name, or count\n",                               /* 17 */
    "-k and -m cannot be combined\n",                                   /* 18 */
    "-b cannot be combined with -k or -m\n",                            /* 19 */
    "error: unexpected argument '",                                     /* 20 */
    "' found\n\n  tip: to pass '",                                      /* 21 */
    "' as a value, use '-- ",                                           /* 22 */
    "'\n\nUsage: sadu [OPTIONS] [PATHS]...\n\nFor more information, try '--help'.\n", /* 23 */
    "error: invalid value '",                                           /* 24 */
    "' for '--",                                                        /* 25 */
    " <TOP>': expected a number\n\nUsage: sadu [OPTIONS] [PATHS]...\n\nFor more information, try '--help'.\n", /* 26 */
    " <MAX_DEPTH>': expected a number\n\nUsage: sadu [OPTIONS] [PATHS]...\n\nFor more information, try '--help'.\n", /* 27 */
    " <THREADS>': expected a number\n\nUsage: sadu [OPTIONS] [PATHS]...\n\nFor more information, try '--help'.\n", /* 28 */
    " <SIZE>': expected a number\n\nUsage: sadu [OPTIONS] [PATHS]...\n\nFor more information, try '--help'.\n", /* 29 */
    "error: a value is required for '--",                               /* 30 */
    " <TOP>' but none was supplied\n\nUsage: sadu [OPTIONS] [PATHS]...\n\nFor more information, try '--help'.\n", /* 31 */
    " <MAX_DEPTH>' but none was supplied\n\nUsage: sadu [OPTIONS] [PATHS]...\n\nFor more information, try '--help'.\n", /* 32 */
    " <THREADS>' but none was supplied\n\nUsage: sadu [OPTIONS] [PATHS]...\n\nFor more information, try '--help'.\n", /* 33 */
    " <SIZE>' but none was supplied\n\nUsage: sadu [OPTIONS] [PATHS]...\n\nFor more information, try '--help'.\n", /* 34 */
    " <GLOB>' but none was supplied\n\nUsage: sadu [OPTIONS] [PATHS]...\n\nFor more information, try '--help'.\n", /* 35 */
    " <FILE>' but none was supplied\n\nUsage: sadu [OPTIONS] [PATHS]...\n\nFor more information, try '--help'.\n", /* 36 */
    " <KEY>' but none was supplied\n\nUsage: sadu [OPTIONS] [PATHS]...\n\nFor more information, try '--help'.\n", /* 37 */
    "ncdu parse error at byte ",                                        /* 38 */
    ": unexpected token\n",                                             /* 39 */
    ": unexpected end of input\n",                                      /* 40 */
    "sadu 0.1.0 is already up to date\n",                               /* 41 */
    "sadu 0.1.0 \xe2\x80\x94 fast disk usage analyzer (Blood bdu target probe)\n"
    "usage: sadu [OPTIONS] [PATH...]\n"
    "\n"
    "  --top N                 show top N entries (default 20; unlimited for --tree/--paths-only/-0)\n"
    "  --json                  emit compact structured JSON summary\n"
    "  --by-ext                include breakdown by file extension\n"
    "  --flat                  single ranked list of dirs and files\n"
    "  --tree                  indented tree with subcell Unicode bars\n"
    "  -d, --max-depth N       limit output depth to N levels\n"
    "  --min-bytes SIZE        only show entries >= SIZE (e.g. 10M, 1.5G)\n"
    "  -a, --apparent          use apparent file sizes instead of disk blocks\n"
    "  --paths-only            print matching paths only (largest first)\n"
    "  -0, --print0            NUL-delimited paths (implies --paths-only)\n"
    "  -j, --threads N         worker threads for parallel scan (0 = auto)\n"
    "  -E, --exclude GLOB      exclude entries matching GLOB (repeatable)\n"
    "  --exclude-caches        skip directories containing CACHEDIR.TAG\n"
    "  --exclude-kernfs        skip virtual kernel filesystems (/proc, /sys, /dev)\n"
    "  -x, --one-file-system   do not cross filesystem boundaries\n"
    "  -o, --export-json FILE  export ncdu JSON v1 (`-` for stdout)\n"
    "  -f, --import-file FILE  import ncdu JSON v1 (`-` for stdin)\n"
    "  -r, --read-only         disable delete in interactive TUI\n"
    "  --no-tui                force non-interactive summary on a TTY\n"
    "  --si                    use decimal SI units (KB/MB/GB)\n"
    "  -s, --summarize         print one total line per path (du-style)\n"
    "  -c, --total             add a grand total line (du-style)\n"
    "  -L, --dereference       follow symlinks (operands and file links)\n"
    "  -l, --count-links       count hard links once per name instead of once per inode\n"
    "  -b                      apparent bytes, block size 1 (du -b)\n"
    "  -k                      print 1K blocks (du-style)\n"
    "  -m                      print 1M blocks (du-style)\n"
    "  -h, --human-readable    human sizes (du -h); implies the ranked view\n"
    "  -t, --threshold SIZE    only print entries >= SIZE\n"
    "      --sort KEY          order ranked rows by size, name, or count\n"
    "      --help              show this help\n"
    "  -V, --version           show version\n"
    "  --self-update           replace this binary with the latest released build\n"
    "      --check             with --self-update: report what would change, write nothing\n"
    "      --version X.Y.Z     with --self-update: install exactly X.Y.Z\n"
    "      --allow-downgrade   with --self-update: permit a target older than this build\n"
    "`--self-update` verifies the published SHA-256 and the new binary before replacing this one, and\n"
    "refuses (exit 2) an install a package manager owns instead of clobbering it.\n", /* 42 help */
    "top",                                                              /* 43 */
    "json",                                                             /* 44 */
    "by-ext",                                                           /* 45 */
    "flat",                                                             /* 46 */
    "tree",                                                             /* 47 */
    "max-depth",                                                        /* 48 */
    "min-bytes",                                                        /* 49 */
    "apparent",                                                         /* 50 */
    "paths-only",                                                       /* 51 */
    "print0",                                                           /* 52 */
    "threads",                                                          /* 53 */
    "exclude",                                                          /* 54 */
    "exclude-caches",                                                   /* 55 */
    "exclude-kernfs",                                                   /* 56 */
    "one-file-system",                                                  /* 57 */
    "export-json",                                                      /* 58 */
    "import-file",                                                      /* 59 */
    "read-only",                                                        /* 60 */
    "no-tui",                                                           /* 61 */
    "si",                                                               /* 62 */
    "summarize",                                                        /* 63 */
    "total",                                                            /* 64 */
    "dereference",                                                      /* 65 */
    "count-links",                                                      /* 66 */
    "human-readable",                                                   /* 67 */
    "threshold",                                                        /* 68 */
    "sort",                                                             /* 69 */
    "help",                                                             /* 70 */
    "version",                                                          /* 71 */
    "self-update",                                                      /* 72 */
    "check",                                                            /* 73 */
    "allow-downgrade",                                                  /* 74 */
    "size",                                                             /* 75 */
    "name",                                                             /* 76 */
    "count",                                                            /* 77 */
    "total=",                                                           /* 78 */
    " (disk; apparent=",                                                /* 79 */
    " (apparent; disk=",                                                /* 80 */
    ")  files=",                                                        /* 81 */
    " symlinks=",                                                       /* 82 */
    " dirs=",                                                           /* 83 */
    " errors=",                                                         /* 84 */
    " scan=",                                                           /* 85 */
    "ms\n",                                                             /* 86 */
    "Largest directories:\n",                                           /* 87 */
    "Largest files:\n",                                                 /* 88 */
    "Largest symlinks:\n",                                              /* 89 */
    "Top entries:\n",                                                   /* 90 */
    "By extension:\n",                                                  /* 91 */
    "total\n",                                                          /* 92 */
    " B",                                                               /* 93 */
    " KiB",                                                             /* 94 */
    " MiB",                                                             /* 95 */
    " GiB",                                                             /* 96 */
    " TiB",                                                             /* 97 */
    " PiB",                                                             /* 98 */
    " EiB",                                                             /* 99 */
    " KB",                                                              /* 100 */
    " MB",                                                              /* 101 */
    " GB",                                                              /* 102 */
    " TB",                                                              /* 103 */
    " PB",                                                              /* 104 */
    " EB",                                                              /* 105 */
    "K",                                                                /* 106 */
    "M",                                                                /* 107 */
    "G",                                                                /* 108 */
    "T",                                                                /* 109 */
    "P",                                                                /* 110 */
    "E",                                                                /* 111 */
    "\xe2\x96\x88",                                                     /* 112 full block */
    "\xe2\x96\x8f",                                                     /* 113 1/8 */
    "\xe2\x96\x8e",                                                     /* 114 2/8 */
    "\xe2\x96\x8d",                                                     /* 115 3/8 */
    "\xe2\x96\x8c",                                                     /* 116 4/8 */
    "\xe2\x96\x8b",                                                     /* 117 5/8 */
    "\xe2\x96\x8a",                                                     /* 118 6/8 */
    "\xe2\x96\x89",                                                     /* 119 7/8 */
    "{\"root\":",                                                       /* 120 */
    ",\"total_bytes\":",                                                 /* 121 */
    ",\"disk_bytes\":",                                                  /* 122 */
    ",\"apparent_bytes\":",                                              /* 123 */
    ",\"file_count\":",                                                  /* 124 */
    ",\"symlink_count\":",                                               /* 125 */
    ",\"dir_count\":",                                                   /* 126 */
    ",\"error_count\":",                                                 /* 127 */
    ",\"scan_ms\":",                                                     /* 128 */
    ",\"top_dirs\":[",                                                   /* 129 */
    "],\"top_files\":[",                                                 /* 130 */
    "],\"entries\":[",                                                   /* 131 */
    "],\"total_entries\":",                                              /* 132 */
    ",\"truncated\":true",                                               /* 133 */
    ",\"by_ext\":[",                                                     /* 134 */
    "{\"path\":",                                                        /* 135 */
    ",\"name\":",                                                        /* 136 */
    ",\"kind\":\"dir\"",                                                /* 137 */
    ",\"kind\":\"file\"",                                               /* 138 */
    ",\"kind\":\"symlink\"",                                            /* 139 */
    ",\"kind\":\"other\"",                                              /* 140 */
    ",\"bytes\":",                                                       /* 141 */
    ",\"share_pct\":",                                                   /* 142 */
    ",\"items\":",                                                       /* 143 */
    ",\"depth\":",                                                       /* 144 */
    "{\"ext\":",                                                         /* 145 */
    ",\"count\":",                                                       /* 146 */
    "{\"total_bytes\":",                                                 /* 147 */
    ",\"roots\":[",                                                      /* 148 */
    "(no ext)",                                                         /* 149 */
    "[1,0,{\"progname\":\"sadu\",\"progver\":\"0.1.0\",\"timestamp\":",   /* 150 */
    "},",                                                               /* 151 */
    "{\"name\":",                                                        /* 152 */
    ",\"asize\":",                                                       /* 153 */
    ",\"dsize\":",                                                       /* 154 */
    ",\"mtime\":",                                                       /* 155 */
    ",\"dev\":",                                                         /* 156 */
    ",\"ino\":",                                                         /* 157 */
    ",\"hlnkc\":true,\"nlink\":",                                        /* 158 */
    ",\"notreg\":true,\"symlink\":true",                                 /* 159 */
    ",\"notreg\":true",                                                  /* 160 */
    "CACHEDIR.TAG",                                                     /* 161 */
    "Signature: 8a477f597d28d172789f06886806bc55",                      /* 162 */
    "/proc",                                                            /* 163 */
    "/sys",                                                             /* 164 */
    "/dev",                                                             /* 165 */
    "asize",                                                            /* 166 */
    "dsize",                                                            /* 167 */
    "mtime",                                                            /* 168 */
    "dev",                                                              /* 169 */
    "ino",                                                              /* 170 */
    "nlink",                                                            /* 171 */
    "hlnkc",                                                            /* 172 */
    "notreg",                                                           /* 173 */
    "symlink",                                                          /* 174 */
    "true",                                                             /* 175 */
    "false",                                                            /* 176 */
    "null",                                                             /* 177 */
    ": cannot write file\n",                                            /* 178 */
    ": cannot open file\n",                                             /* 179 */
    "error: unexpected argument '-",                                    /* 180 */
    "error: invalid value '",                                           /* 181 unused */
    ": u64\n",                                                          /* 182 */
    ": i64\n",                                                          /* 183 */
    ": str\n",                                                          /* 184 */
    ": bool\n",                                                         /* 185 */
    ": a JSON value\n",                                                 /* 186 */
    ": ncdu metadata object\n",                                         /* 187 */
    ": non-empty entry name\n",                                         /* 188 */
    ": entry name without NUL byte\n",                                  /* 189 */
    ": unsupported ncdu version\n",                                     /* 190 */
    ": end of input\n",                                                 /* 191 */
    ": expected an ncdu JSON export beginning with '['\n",              /* 192 */
    ": `,` or `}`\n",                                                   /* 193 */
    ": `,` or `]`\n",                                                   /* 194 */
    ": `:`\n",                                                          /* 195 */
    ": unexpected eof\n",                                               /* 196 */
    "''",                                                               /* 197 */
    ": Is a directory\n",                                               /* 198 */
    "': Is a directory\n",                                              /* 199 */
    ": Read-only file system\n",                                        /* 200 */
    "': Read-only file system\n",                                       /* 201 */
    "\\t",                                                              /* 202 */
    "\\n",                                                              /* 203 */
    "\\r",                                                              /* 204 */
    "\\\\",                                                             /* 205 */
    "\\x",                                                              /* 206 */
    ".",                                                                /* 207 */
    "No such file or directory",                                        /* 208 */
    "Permission denied",                                                /* 209 */
    "Not a directory",                                                  /* 210 */
    "File name too long",                                               /* 211 */
    "Too many levels of symbolic links",                                /* 212 */
    "Is a directory",                                                   /* 213 */
    "Read-only file system",                                            /* 214 */
    "-o/--export-json accepts exactly one path\n",                      /* 215 */
    "Input/output error",                                               /* 216 */
    ",\"error\":\"",                                                    /* 217 */
    "\",\"total_bytes\":0,\"disk_bytes\":0,\"apparent_bytes\":0,\"file_count\":0,\"symlink_count\":0,\"dir_count\":0,\"error_count\":1,\"scan_ms\":", /* 218 */
    ",\"top_dirs\":[],\"top_files\":[],\"entries\":[],\"total_entries\":0}\n", /* 219 */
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
 * -2 on error. dtype_out receives the raw d_type. */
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

/* out: [0]=mode [1]=size [2]=mtime_sec [3]=mtime_nsec [4]=dev
 * [5]=ino [6]=nlink [7]=blocks(512-byte units). Returns 0 on success
 * or the errno value on failure. */
static int fill_stat(const struct stat *st, unsigned long *out)
{
    out[0] = (unsigned long)st->st_mode;
    out[1] = (unsigned long)(long long)st->st_size;
    out[2] = (unsigned long)(long long)st->st_mtim.tv_sec;
    out[3] = (unsigned long)st->st_mtim.tv_nsec;
    out[4] = (unsigned long)st->st_dev;
    out[5] = (unsigned long)st->st_ino;
    out[6] = (unsigned long)st->st_nlink;
    out[7] = (unsigned long)(long long)st->st_blocks;
    return 0;
}

int lstat_info(const char *path, unsigned long *out)
{
    struct stat st;
    if (lstat(path, &st) != 0) return errno;
    return fill_stat(&st, out);
}

int stat_info(const char *path, unsigned long *out)
{
    struct stat st;
    if (stat(path, &st) != 0) return errno;
    return fill_stat(&st, out);
}

char *read_file(const char *path, unsigned long *size_out)
{
    FILE *file = fopen(path, "rb");
    if (!file) { size_out[1] = (unsigned long)errno; return NULL; }
    size_t cap = 65536;
    size_t len = 0;
    char *buf = malloc(cap);
    if (!buf) { size_out[1] = (unsigned long)ENOMEM; fclose(file); return NULL; }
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
    int e = errno;
    fclose(file);
    if (bad) { size_out[1] = (unsigned long)(e ? e : EIO); free(buf); return NULL; }
    *size_out = len;
    return buf;
}

char *read_stdin_all(unsigned long *size_out)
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
        size_t got = fread(buf + len, 1, cap - len, stdin);
        len += got;
        if (got == 0) break;
    }
    *size_out = len;
    return buf;
}

/* Returns 0 on success or errno on failure. */
int write_file(const char *path, const char *buf, unsigned long len)
{
    FILE *file = fopen(path, "wb");
    if (!file) return errno;
    if (len > 0 && fwrite(buf, 1, len, file) != len) {
        int e = errno;
        fclose(file);
        return e ? e : EIO;
    }
    if (fclose(file) != 0) return errno;
    return 0;
}

unsigned long now_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (unsigned long)ts.tv_sec * 1000UL + (unsigned long)(ts.tv_nsec / 1000000);
}

unsigned long now_epoch(void)
{
    return (unsigned long)time(NULL);
}

long realpath_into(const char *path, char *buf, unsigned long cap)
{
    char *resolved = realpath(path, NULL);
    if (!resolved) return -1;
    size_t n = strlen(resolved);
    if (n >= cap) n = cap - 1;
    memcpy(buf, resolved, n);
    buf[n] = '\0';
    free(resolved);
    return (long)n;
}
