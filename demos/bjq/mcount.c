// malloc counter shim: counts malloc/calloc/realloc/free and requested bytes.
// Prints one MCOUNT line to stderr at exit. Uses dlsym(RTLD_NEXT).
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void *(*real_malloc)(size_t);
static void *(*real_calloc)(size_t, size_t);
static void *(*real_realloc)(void *, size_t);
static void (*real_free)(void *);
static long n_malloc, n_calloc, n_realloc, n_free;
static unsigned long long bytes;
static int resolving;
static char early_buf[65536];
static size_t early_off;

static void resolve(void) {
    if (real_malloc) return;
    resolving = 1;
    real_malloc = dlsym(RTLD_NEXT, "malloc");
    real_calloc = dlsym(RTLD_NEXT, "calloc");
    real_realloc = dlsym(RTLD_NEXT, "realloc");
    real_free = dlsym(RTLD_NEXT, "free");
    resolving = 0;
}

static void *early(size_t n) {
    n = (n + 15) & ~15UL;
    if (early_off + n > sizeof early_buf) return NULL;
    void *p = early_buf + early_off; early_off += n; return p;
}

void *malloc(size_t n) {
    if (resolving || !real_malloc) { resolve(); if (!real_malloc) return early(n); }
    n_malloc++; bytes += n; return real_malloc(n);
}
void *calloc(size_t a, size_t b) {
    if (resolving || !real_calloc) { resolve(); if (!real_calloc) { void *p = early(a*b); if (p) memset(p,0,a*b); return p; } }
    n_calloc++; bytes += a * b; return real_calloc(a, b);
}
void *realloc(void *p, size_t n) {
    resolve();
    if (p >= (void*)early_buf && p < (void*)(early_buf + sizeof early_buf)) {
        void *q = real_malloc(n); if (q) memcpy(q, p, n); n_realloc++; bytes += n; return q;
    }
    n_realloc++; bytes += n; return real_realloc(p, n);
}
void free(void *p) {
    if (!p) return;
    if (p >= (void*)early_buf && p < (void*)(early_buf + sizeof early_buf)) return;
    resolve(); n_free++; real_free(p);
}
__attribute__((destructor)) static void report(void) {
    fprintf(stderr, "MCOUNT malloc=%ld calloc=%ld realloc=%ld free=%ld bytes=%llu\n",
            n_malloc, n_calloc, n_realloc, n_free, bytes);
}
