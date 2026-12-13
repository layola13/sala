/* Minimal C platform shim for slev: process entry, file IO, clock
 * and literal strings. All Levenshtein logic lives in slev.sla. */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <errno.h>

extern int sla__slev_run(int argc, char **argv);

int main(int argc, char **argv)
{
    return sla__slev_run(argc, argv);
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

static const char *const LITERALS[] = {
    "slev 0.1.0\n",                                                     /* 0 */
    "slev: ",                                                           /* 1 */
    "usage: slev [--bytes] [--max N] [--algo auto|dp|bit] A B\n       slev -f FILEA FILEB\n       slev --batch [--max N]   (stdin lines: A<TAB>B)\n", /* 2 */
    ": cannot read file\n",                                             /* 3 */
    ">\n",                                                              /* 4 */
    ">\n",                                                              /* 5 */
    "invalid option\n",                                                 /* 6 */
};

const char *lit(int id)
{
    if (id < 0 || id >= (int)(sizeof(LITERALS) / sizeof(LITERALS[0]))) return "";
    return LITERALS[id];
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

unsigned long now_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (unsigned long)ts.tv_sec * 1000UL + (unsigned long)(ts.tv_nsec / 1000000);
}
