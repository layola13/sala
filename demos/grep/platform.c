#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <immintrin.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/mman.h>
#include <unistd.h>

extern int sla__sagrep_run(int argc, char **argv);
extern int sla__scan_file(const char *, int, const char *, size_t, size_t);
extern int sla__scan_path(const char *, int, const char *, size_t, size_t, int, int);
extern int sla__scan_small_data(const void *, size_t, const char *, int, const char *, size_t, size_t, int);
size_t recursive_anchor(const unsigned char *, size_t);
const unsigned char *first_text_match(const unsigned char *, size_t, const unsigned char *, size_t, size_t);
extern long sla__scan_span(const void *, const void *, size_t, FILE *, const char *, int,
                           const char *, size_t, size_t, size_t, size_t);
int list_path(FILE *out, const char *path);
int report_error(const char *path, const char *reason);
const unsigned char *find_literal(const unsigned char *, size_t, const unsigned char *, size_t, size_t);

enum { SEARCH_WORKERS = 8, SEARCH_QUEUE = 64 };
struct path_task { char *path; int directory; };
static struct {
    pthread_t threads[SEARCH_WORKERS];
    pthread_mutex_t mutex;
    pthread_cond_t ready, space;
    struct path_task paths[SEARCH_QUEUE];
    size_t head, count;
    const char *pattern;
    size_t plen, flags;
    int workers, done, status, cooperative_output;
} jobs = {.mutex = PTHREAD_MUTEX_INITIALIZER, .ready = PTHREAD_COND_INITIALIZER,
          .space = PTHREAD_COND_INITIALIZER};

static _Thread_local FILE *worker_output;
static _Thread_local unsigned char entry_type;
/* Borrowed only during the synchronous scan of a regular child in the
 * current directory worker. Never placed in a queue or used after readdir. */
static _Thread_local const char *near_path, *near_name;
static _Thread_local int near_fd;
static _Thread_local unsigned char small_input[64 * 1024];
static struct path_task pending_paths[16];
static int root_dir_streak; /* main producer only, reset per explicit root */
struct subtree_output { char *text; size_t length, files; int status; };
static _Thread_local struct subtree_output *subtree;

static int combine_status(int a, int b)
{
    return a == 2 || b == 2 ? 2 : a == 0 || b == 0 ? 0 : 1;
}

/* The old owner can hand an already complete, independent batch to another
 * active writer. No extra thread, no data copy, no unbounded pending bytes.
 * One writer drains at a time. Dispatch order between different files is
 * unspecified as before; a file's complete records remain in its one batch.
 * Small, over-budget, terminal and other-mode publications take the old path. */
enum { BATCHES = 8, PENDING_BYTES = 1024 * 1024, HANDOFF_MIN = 4096 };
struct publication { char *text, *label; size_t len, charge; };
static struct {
    pthread_mutex_t lock;
    struct publication queue[BATCHES];
    size_t first, count, bytes;
    int draining;
} publication = {.lock = PTHREAD_MUTEX_INITIALIZER};

static int write_owned_batch(char *text, size_t n, const char *path)
{
    int status = 1;
    if (n && fwrite(text, 1, n, stdout) != n) status = report_error(path, NULL);
    free(text);
    return status;
}

static int publish_owned_batch(char *text, size_t n, const char *path)
{
    if (!jobs.cooperative_output || n < HANDOFF_MIN || n > PENDING_BYTES)
        return write_owned_batch(text, n, path);
    pthread_mutex_lock(&publication.lock);
    if (publication.draining) {
        size_t label_size = strlen(path) + 1;
        if (publication.count < BATCHES && n <= PENDING_BYTES - publication.bytes &&
            label_size <= PENDING_BYTES - publication.bytes - n) {
            char *owned_label = strdup(path);
            if (owned_label) {
                size_t at = (publication.first + publication.count) % BATCHES;
                publication.queue[at] = (struct publication){text, owned_label, n, n + label_size};
                ++publication.count;
                publication.bytes += n + label_size;
                pthread_mutex_unlock(&publication.lock);
                return 1;
            }
        }
        pthread_mutex_unlock(&publication.lock);
        return write_owned_batch(text, n, path);
    }
    publication.draining = 1;
    pthread_mutex_unlock(&publication.lock);

    int status = write_owned_batch(text, n, path);
    for (;;) {
        pthread_mutex_lock(&publication.lock);
        if (!publication.count) {
            publication.draining = 0;
            pthread_mutex_unlock(&publication.lock);
            return status;
        }
        struct publication next = publication.queue[publication.first];
        publication.first = (publication.first + 1) % BATCHES;
        --publication.count;
        publication.bytes -= next.charge;
        pthread_mutex_unlock(&publication.lock);
        status = combine_status(status, write_owned_batch(next.text, next.len, next.label));
        free(next.label);
    }
}

/* Same output boundary as the regular task path: at most eight files are
 * staged at a time, never a whole subtree. No partial line is interleaved. */
static void flush_subtree(struct subtree_output *s, const char *path)
{
    if (worker_output) {
        if (fclose(worker_output)) s->status = report_error(path, NULL);
        s->status = combine_status(s->status, publish_owned_batch(s->text, s->length, path));
        worker_output = NULL;
    }
    s->text = NULL;
    s->files = s->length = 0;
}
static size_t pending_count;

static void *read_small_fd(int fd, size_t *size);

void *read_small_path(const char *path, size_t *size)
{
    int flags = O_RDONLY | O_CLOEXEC | O_NONBLOCK;
    int fd = path == near_path ? openat(near_fd, near_name, flags) : open(path, flags);
    if (fd < 0) return NULL;
    return read_small_fd(fd, size);
}

static void *read_small_fd(int fd, size_t *size)
{
    size_t len = 0;
    while (len < sizeof small_input) {
        ssize_t got = read(fd, small_input + len, sizeof small_input - len);
        if (got == 0) break;
        if (got < 0 && errno == EINTR) continue;
        if (got < 0) { len = sizeof small_input; break; }
        len += got;
    }
    if (close(fd) || len == sizeof small_input) return NULL;
    *size = len;
    return small_input;
}

/* Only a worker traversing its own open directory may borrow readdir's
 * name. A miss needs no rendered pathname. On a hit the caller immediately
 * consumes the same TLS bytes before advancing the directory. All other
 * objects, read failures and oversized files stay on the ordinary path. */
int has_local_directory(void) { return subtree != NULL; }
long prepare_local_regular(DIR *parent, const char *name, const unsigned char *pattern, size_t plen)
{
    if (!subtree || entry_type != DT_REG) return -1;
    int parentfd = dirfd(parent);
    if (parentfd < 0) return -1;
    int fd = openat(parentfd, name, O_RDONLY | O_CLOEXEC | O_NONBLOCK);
    if (fd < 0) return -1;
    size_t size = 0;
    if (!read_small_fd(fd, &size)) return -1;
    size_t anchor = recursive_anchor(pattern, plen);
    if (!first_text_match(small_input, size, pattern, plen, anchor)) return -2;
    return (long)size;
}

static long thread_limit(long fallback)
{
    const char *value = getenv("SAGREP_THREADS");
    long count = value ? strtol(value, NULL, 10) : fallback;
    return count < 1 ? 1 : count > SEARCH_WORKERS ? SEARCH_WORKERS : count;
}

struct span_job {
    const unsigned char *buf;
    size_t size;
    const char *pattern;
    size_t plen, flags, anchor;
    FILE *out;
    char *text;
    size_t length;
    long hits;
    int binary;
};

static long scan_sparse_chunks(const unsigned char *, size_t, FILE *, const char *,
                               size_t, size_t, size_t, int *, size_t);

static void *span_worker(void *arg)
{
    struct span_job *job = arg;
    FILE *stage = NULL;
    if (job->out) {
        stage = open_memstream(&job->text, &job->length);
        if (!stage) { job->hits = -1; return NULL; }
        job->hits = scan_sparse_chunks(job->buf, job->size, stage, job->pattern,
                                      job->plen, job->flags, job->anchor, &job->binary, 256 * 1024);
        if (fclose(stage)) job->hits = -1;
        return NULL;
    }
    job->hits = sla__scan_span(job->buf, job->buf, job->size, stage, NULL, 0,
                              job->pattern, job->plen, job->flags, 1, job->anchor);
    return NULL;
}

__attribute__((target("avx2")))
static unsigned sparse_screen(const unsigned char *buf, size_t size, unsigned char anchor,
                              size_t *first, size_t *after)
{
    /* Keep coarse bounds for candidate bytes while checking every byte for
     * NUL. A rare hit need not rescan the whole worker window. */
    __m256i minimum = _mm256_set1_epi8(-1), minimum2 = minimum;
    const __m256i key = _mm256_set1_epi8(anchor);
    size_t i = 0;
    *first = size;
    *after = 0;
    while (size - i >= 1024) {
        const size_t tile = i;
        __m256i m0 = _mm256_setzero_si256(), m1 = m0;
        for (unsigned k = 0; k < 8; ++k, i += 128) {
            const __m256i a = _mm256_loadu_si256((const __m256i *)(buf + i));
            const __m256i b = _mm256_loadu_si256((const __m256i *)(buf + i + 32));
            const __m256i c = _mm256_loadu_si256((const __m256i *)(buf + i + 64));
            const __m256i e = _mm256_loadu_si256((const __m256i *)(buf + i + 96));
            minimum = _mm256_min_epu8(minimum, _mm256_min_epu8(a, b));
            minimum2 = _mm256_min_epu8(minimum2, _mm256_min_epu8(c, e));
            m0 = _mm256_or_si256(m0, _mm256_or_si256(_mm256_cmpeq_epi8(a, key), _mm256_cmpeq_epi8(b, key)));
            m1 = _mm256_or_si256(m1, _mm256_or_si256(_mm256_cmpeq_epi8(c, key), _mm256_cmpeq_epi8(e, key)));
        }
        if (_mm256_movemask_epi8(_mm256_or_si256(m0, m1))) {
            if (*first == size) *first = tile;
            *after = i;
        }
    }
    unsigned zero = _mm256_movemask_epi8(_mm256_cmpeq_epi8(
        _mm256_min_epu8(minimum, minimum2), _mm256_setzero_si256())) != 0;
    size_t tail = size - i;
    if (tail && memchr(buf + i, 0, tail)) zero = 1;
    if (tail && memchr(buf + i, anchor, tail)) {
        if (*first == size) *first = i;
        *after = size;
    }
    unsigned result = zero | ((*after != 0) << 1);
    return result;
}

/* Keep the NUL check and match search on the same cache-resident span. */
static long scan_sparse_chunks(const unsigned char *buf, size_t size, FILE *stage,
                               const char *pattern, size_t plen, size_t flags,
                               size_t anchor, int *binary, size_t window)
{
    long hits = 0;
    while (size) {
        size_t count = size;
        if (size > window) {
            const unsigned char *nl = memchr(buf + window, '\n', size - window);
            if (nl) count = (size_t)(nl - buf) + 1;
        }
        size_t first = 0, after = count;
        unsigned screen = __builtin_cpu_supports("avx2")
            ? sparse_screen(buf, count, (unsigned char)pattern[anchor & 255], &first, &after)
            : (memchr(buf, 0, count) != NULL) | ((memchr(buf, (unsigned char)pattern[anchor & 255], count) != NULL) << 1);
        *binary |= screen & 1;
        if (screen & 2) {
            /* Every matching literal contains its anchor on the same line.
             * Include that entire line, even across tile boundaries; file
             * NUL scanning is never trimmed. This path has no line numbering. */
            if (first) {
                const unsigned char *nl = memrchr(buf, '\n', first);
                first = nl ? (size_t)(nl - buf) + 1 : 0;
            }
            if (after < count) {
                const unsigned char *nl = memchr(buf + after, '\n', count - after);
                after = nl ? (size_t)(nl - buf) + 1 : count;
            }
            hits += sla__scan_span(buf + first, buf + first, after - first, *binary ? NULL : stage,
                                   NULL, 0, pattern, plen, flags, 1, anchor);
        }
        buf += count;
        size -= count;
    }
    return hits;
}

static long scan_sparse_serial(const unsigned char *buf, size_t size, FILE *out,
                               const char *pattern, size_t plen, size_t flags,
                               size_t anchor, int *binary)
{
    char *text = NULL;
    size_t length = 0;
    FILE *stage = open_memstream(&text, &length);
    if (!stage) return -1;
    long hits = scan_sparse_chunks(buf, size, stage, pattern, plen, flags, anchor, binary, 64 * 1024);
    if (fclose(stage) || (!*binary && length && fwrite(text, 1, length, out) != length)) hits = -1;
    free(text);
    return hits;
}

long parallel_span(const unsigned char *buf, size_t size, FILE *out,
                   const char *pattern, size_t plen, size_t flags, size_t anchor,
                   int *binary)
{
    long limit = thread_limit(4);
    if (size < 8 * 1024 * 1024 || (flags & 18)) return -2;
    /* Dense output is faster with one writer and no staging copies. */
    if (out) {
        size_t sample_size = 65536;
        const unsigned char *sample = buf;
        const unsigned char *end = buf + sample_size;
        for (int i = 0; i < 32; ++i) {
            const unsigned char *hit = find_literal(sample, end - sample,
                (const unsigned char *)pattern, plen, anchor);
            if (!hit) break;
            if (i == 31) return -2;
            sample = hit + plen;
        }
    }
    if (limit == 1)
        return out ? scan_sparse_serial(buf, size, out, pattern, plen, flags, anchor, binary) : -2;
    struct span_job spans[SEARCH_WORKERS] = {0};
    pthread_t threads[SEARCH_WORKERS];
    int started[SEARCH_WORKERS] = {0};
    size_t start = 0;
    int count = 0;
    for (long i = 1; i <= limit && start < size; ++i) {
        size_t end = size;
        if (i < limit) {
            size_t split = size / limit * i;
            if (split <= start) continue;
            const unsigned char *nl = memchr(buf + split, '\n', size - split);
            if (nl) end = (size_t)(nl - buf) + 1;
        }
        spans[count++] = (struct span_job){.buf = buf + start, .size = end - start,
            .pattern = pattern, .plen = plen, .flags = flags, .anchor = anchor, .out = out};
        start = end;
    }
    if (count == 1) return -2;
    for (int i = 1; i < count; ++i) {
        started[i] = pthread_create(&threads[i], NULL, span_worker, &spans[i]) == 0;
        if (!started[i]) span_worker(&spans[i]);
    }
    span_worker(&spans[0]);
    long hits = 0;
    for (int i = 0; i < count; ++i) {
        if (started[i]) pthread_join(threads[i], NULL);
        *binary |= spans[i].binary;
        if (spans[i].hits < 0) hits = -1;
        if (hits >= 0) hits += spans[i].hits;
    }
    for (int i = 0; i < count; ++i) {
        if (hits >= 0 && !*binary && spans[i].length &&
            fwrite(spans[i].text, 1, spans[i].length, out) != spans[i].length) hits = -1;
        free(spans[i].text);
    }
    if (hits < 0) errno = EIO;
    return hits;
}

static void *search_worker(void *unused)
{
    (void)unused;
    char names[16384];
    size_t used = 0;
    struct path_task batch[8];
    size_t next = 0, available = 0;
    int worker_status = 1;
    char *text = NULL;
    size_t length = 0;
    pthread_mutex_lock(&jobs.mutex);
    for (;;) {
        if (next == available) {
            while (!jobs.count && !jobs.done) pthread_cond_wait(&jobs.ready, &jobs.mutex);
            if (!jobs.count) break;
            available = (jobs.count + 1) / 2;
            if (available > sizeof batch / sizeof *batch) available = sizeof batch / sizeof *batch;
            /* Do not let one worker reserve several whole sibling directories,
             * or share a directory's output stage with an ordinary file batch. */
            if (jobs.paths[jobs.head].directory) available = 1;
            else for (size_t i = 1; i < available; ++i)
                if (jobs.paths[(jobs.head + i) % SEARCH_QUEUE].directory) { available = i; break; }
            next = 0;
            for (size_t i = 0; i < available; ++i) {
                batch[i] = jobs.paths[jobs.head];
                jobs.head = (jobs.head + 1) % SEARCH_QUEUE;
            }
            jobs.count -= available;
            pthread_cond_signal(&jobs.space);
            pthread_mutex_unlock(&jobs.mutex);
            if (!(jobs.flags & 16) && !batch[0].directory) worker_output = open_memstream(&text, &length);
        }
        struct path_task task = batch[next++];
        char *path = task.path;
        int status;
        if (task.directory) {
            struct subtree_output sub = {.status = 1};
            subtree = &sub;
            status = sla__scan_path(path, 1, jobs.pattern, jobs.plen, jobs.flags, 0, 1);
            flush_subtree(&sub, path);
            subtree = NULL;
            status = combine_status(status, sub.status);
        } else if (jobs.flags & 16) {
            status = sla__scan_file(path, 1, jobs.pattern, jobs.plen, jobs.flags | 192);
            if (status == 0) {
                size_t len = strlen(path);
                if (len >= sizeof names) {
                    status = list_path(stdout, path);
                } else {
                    if (len + 1 > sizeof names - used) {
                        if (fwrite(names, 1, used, stdout) != used) status = report_error(path, NULL);
                        used = 0;
                    }
                    memcpy(names + used, path, len);
                    used += len;
                    names[used++] = '\n';
                }
            }
        } else {
            status = sla__scan_file(path, 1, jobs.pattern, jobs.plen, jobs.flags | 128);
            if (next == available && worker_output) {
                if (fclose(worker_output) != 0) status = report_error(path, NULL);
                status = combine_status(status, publish_owned_batch(text, length, path));
                text = NULL;
                length = 0;
                worker_output = NULL;
            }
        }
        free(path);
        if (status == 2 || worker_status == 1) worker_status = status;
        if (next < available) continue;
        pthread_mutex_lock(&jobs.mutex);
    }
    if (worker_status == 2 || jobs.status == 1) jobs.status = worker_status;
    pthread_mutex_unlock(&jobs.mutex);
    if (used && fwrite(names, 1, used, stdout) != used) {
        report_error("standard output", NULL);
        pthread_mutex_lock(&jobs.mutex);
        jobs.status = 2;
        pthread_mutex_unlock(&jobs.mutex);
    }
    return NULL;
}

int start_workers(const char *pattern, size_t plen, size_t flags)
{
    long requested = thread_limit((flags & 16) ? 4 : SEARCH_WORKERS);
    if (requested <= 1) return 0;
    jobs.pattern = pattern;
    jobs.plen = plen;
    jobs.flags = flags;
    jobs.cooperative_output = flags == 1 && !isatty(STDOUT_FILENO);
    jobs.done = 0;
    jobs.status = 1;
    root_dir_streak = 0;
    for (; jobs.workers < requested; ++jobs.workers) {
        if (pthread_create(&jobs.threads[jobs.workers], NULL, search_worker, NULL)) break;
    }
    return jobs.workers;
}

static void submit_pending(void)
{
    if (!pending_count) return;
    pthread_mutex_lock(&jobs.mutex);
    while (SEARCH_QUEUE - jobs.count < pending_count)
        pthread_cond_wait(&jobs.space, &jobs.mutex);
    for (size_t i = 0; i < pending_count; ++i) {
        jobs.paths[(jobs.head + jobs.count) % SEARCH_QUEUE] = pending_paths[i];
        ++jobs.count;
    }
    pending_count = 0;
    pthread_cond_broadcast(&jobs.ready);
    pthread_mutex_unlock(&jobs.mutex);
}

int enqueue_file(char *path, DIR *parent, const char *name, long prepared)
{
    if (subtree) {
        /* A directory-owned traversal never blocks on its own global queue. */
        if (!subtree->files) worker_output = open_memstream(&subtree->text, &subtree->length);
        near_fd = dirfd(parent);
        if (near_fd >= 0) { near_path = path; near_name = name; }
        const int result = prepared >= 0
            ? sla__scan_small_data(small_input, (size_t)prepared, path, 1, jobs.pattern, jobs.plen, jobs.flags | 128, 1)
            : sla__scan_file(path, 1, jobs.pattern, jobs.plen, jobs.flags | 128);
        near_path = near_name = NULL;
        subtree->status = combine_status(subtree->status, result);
        if (++subtree->files == 8) flush_subtree(subtree, path);
        free(path);
        return 1;
    }
    if (!jobs.workers) return 0;
    pending_paths[pending_count++] = (struct path_task){path, 0};
    if (pending_count == sizeof pending_paths / sizeof *pending_paths) submit_pending();
    return 1;
}

/* A root beginning with a pool's worth of sibling directories exposes enough
 * independent traversal to distribute. A narrow or mixed root retains the
 * normal per-file queue; --files, -l, and single-thread paths are unchanged. */
int enqueue_root_dir(char *path, int kind)
{
    if (!jobs.workers || root_dir_streak < 0) return 0;
    if (root_dir_streak < jobs.workers) {
        if (kind != 1) { root_dir_streak = -1; return 0; }
        if (++root_dir_streak < jobs.workers) return 0;
    }
    if (kind != 1) return 0;
    pending_paths[pending_count++] = (struct path_task){path, 1};
    if (pending_count == sizeof pending_paths / sizeof *pending_paths) submit_pending();
    return 1;
}

int finish_workers(void)
{
    if (!jobs.workers) return 1;
    submit_pending();
    pthread_mutex_lock(&jobs.mutex);
    jobs.done = 1;
    pthread_cond_broadcast(&jobs.ready);
    pthread_mutex_unlock(&jobs.mutex);
    for (int i = 0; i < jobs.workers; ++i) pthread_join(jobs.threads[i], NULL);
    jobs.workers = 0;
    return jobs.status;
}

int main(int argc, char **argv)
{
    /* Keep normal terminal line buffering; batch ordinary redirected output.
     * The caller's complete output is still flushed before returning. */
    static char stdio_output[128 * 1024];
    if (!isatty(STDOUT_FILENO)) (void)setvbuf(stdout, stdio_output, _IOFBF, sizeof stdio_output);
    return sla__sagrep_run(argc, argv); /* checks fflush and ferror itself */
}

char *arg_at(char **argv, unsigned long index) { return argv[index]; }
FILE *standard_input(void) { return stdin; }
FILE *standard_output(void) { return worker_output ? worker_output : stdout; }

/* A bounded producer/consumer for redirected dense text. Only the main
 * search producer publishes into this stream. Its writer emits complete
 * in-order byte blocks. Ordinary terminal and single-thread behavior stays
 * on the existing FILE path. */
enum { DENSE_SLOTS = 4, DENSE_BYTES = 128 * 1024 };
struct dense_output {
    pthread_t thread;
    pthread_mutex_t lock;
    pthread_cond_t queued, room;
    FILE *out;
    unsigned write_index, read_index, count;
    size_t used, length[DENSE_SLOTS];
    int done, error, producer_error;
    unsigned char blocks[DENSE_SLOTS][DENSE_BYTES];
};
static _Thread_local struct dense_output *active_dense;

static void *drain_dense(void *arg)
{
    struct dense_output *s = arg;
    pthread_mutex_lock(&s->lock);
    for (;;) {
        while (!s->count && !s->done) pthread_cond_wait(&s->queued, &s->lock);
        if (!s->count) break;
        unsigned i = s->read_index;
        size_t n = s->length[i];
        pthread_mutex_unlock(&s->lock);
        int problem = fwrite(s->blocks[i], 1, n, s->out) != n ? (errno ? errno : EIO) : 0;
        pthread_mutex_lock(&s->lock);
        s->read_index = (i + 1) % DENSE_SLOTS;
        --s->count;
        if (problem) s->error = problem;
        pthread_cond_signal(&s->room);
        if (problem) break;
    }
    pthread_mutex_unlock(&s->lock);
    return NULL;
}

int begin_dense_output(FILE *out, size_t n)
{
    if (out != stdout || n < 8 * 1024 * 1024 || active_dense || isatty(fileno(out)) || thread_limit(4) <= 1) return 0;
    struct dense_output *s = calloc(1, sizeof *s);
    if (!s) return 0;
    s->out = out;
    if (pthread_mutex_init(&s->lock, NULL)) goto released;
    if (pthread_cond_init(&s->queued, NULL)) goto mutex_owned;
    if (pthread_cond_init(&s->room, NULL)) goto queued_owned;
    if (pthread_create(&s->thread, NULL, drain_dense, s)) goto room_owned;
    active_dense = s;
    return 1;
room_owned:
    pthread_cond_destroy(&s->room);
queued_owned:
    pthread_cond_destroy(&s->queued);
mutex_owned:
    pthread_mutex_destroy(&s->lock);
released:
    free(s);
    return 0; /* no output was emitted by this path */
}

static void publish_dense(struct dense_output *s)
{
    if (!s->used || s->producer_error) return;
    pthread_mutex_lock(&s->lock);
    if (!s->error) {
        s->length[s->write_index] = s->used;
        s->write_index = (s->write_index + 1) % DENSE_SLOTS;
        ++s->count;
        pthread_cond_signal(&s->queued);
        /* Do not fill the next slot until the consumer has released it. */
        while (s->count == DENSE_SLOTS && !s->error) pthread_cond_wait(&s->room, &s->lock);
    }
    s->producer_error = s->error;
    s->used = 0;
    pthread_mutex_unlock(&s->lock);
}

static void append_dense(struct dense_output *s, const unsigned char *p, size_t n)
{
    while (n && !s->producer_error) {
        size_t take = DENSE_BYTES - s->used;
        if (take > n) take = n;
        memcpy(s->blocks[s->write_index] + s->used, p, take);
        s->used += take; p += take; n -= take;
        if (s->used == DENSE_BYTES) publish_dense(s);
    }
}

int finish_dense_output(int started)
{
    if (!started) return 0;
    struct dense_output *s = active_dense;
    active_dense = NULL;
    publish_dense(s);
    pthread_mutex_lock(&s->lock);
    s->done = 1;
    pthread_cond_signal(&s->queued);
    pthread_mutex_unlock(&s->lock);
    pthread_join(s->thread, NULL);
    int failure = s->error;
    pthread_cond_destroy(&s->room); pthread_cond_destroy(&s->queued);
    pthread_mutex_destroy(&s->lock); free(s);
    if (failure) { errno = failure; return -1; }
    return 0;
}

void emit_line(FILE *out, const char *path, int prefix, const void *line, size_t size,
               size_t number, size_t numbered, const void *newline)
{
    if (active_dense && out == active_dense->out && !prefix && !numbered) {
        append_dense(active_dense, line, size);
        if (!newline) append_dense(active_dense, (const unsigned char *)"\n", 1);
        return;
    }
    /* Only the shared stdout fallback needs a lock. Normal recursive workers
     * write into a private stream and publish a whole file at once. */
    int shared = out == stdout && !worker_output && jobs.workers != 0;
    if (shared) flockfile(out);
    if (prefix) {
        fwrite_unlocked(path, 1, strlen(path), out);
        putc_unlocked(':', out);
    }
    if (numbered) fprintf(out, "%zu:", number);
    fwrite_unlocked(line, 1, size, out);
    if (!newline) putc_unlocked('\n', out);
    if (shared) funlockfile(out);
}
void *null_pointer(void) { return NULL; }
void *resize_buffer(void *buf, size_t size) { return realloc(buf, size); }
size_t count_newlines(const unsigned char *buf, size_t len)
{
    size_t count = 0;
    for (size_t i = 0; i < len; ++i) count += buf[i] == '\n';
    return count;
}

__attribute__((target("avx2")))
static size_t fold_vectors(unsigned char *buf, const unsigned char *src, size_t len)
{
    size_t i = 0;
    const __m256i lo = _mm256_set1_epi8('A' - 1);
    const __m256i hi = _mm256_set1_epi8('Z' + 1);
    const __m256i bit = _mm256_set1_epi8(32);
    for (; len - i >= 32; i += 32) {
        __m256i x = _mm256_loadu_si256((const __m256i *)(src + i));
        __m256i mask = _mm256_and_si256(_mm256_cmpgt_epi8(x, lo), _mm256_cmpgt_epi8(hi, x));
        _mm256_storeu_si256((__m256i *)(buf + i), _mm256_or_si256(x, _mm256_and_si256(mask, bit)));
    }
    return i;
}

void fold_ascii_copy(unsigned char *buf, const unsigned char *src, size_t len)
{
    size_t i = __builtin_cpu_supports("avx2") ? fold_vectors(buf, src, len) : 0;
    for (; i < len; ++i) {
        unsigned char b = src[i];
        buf[i] = b >= 'A' && b <= 'Z' ? b | 32 : b;
    }
}

/* Prefer an uncommon byte in English text. The complete comparison decides
 * correctness, so the ordering only controls how many candidates survive. */
/* Return the original span if ASCII folding cannot change a byte. Only
 * scratch is written; the immutable original is always used for output. */
__attribute__((target("avx2")))
static int has_ascii_upper(const unsigned char *src, size_t n)
{
    const __m256i lo = _mm256_set1_epi8('A' - 1), hi = _mm256_set1_epi8('Z' + 1);
    size_t i = 0;
    for (; n - i >= 32; i += 32) {
        const __m256i v = _mm256_loadu_si256((const __m256i *)(src + i));
        if (_mm256_movemask_epi8(_mm256_and_si256(_mm256_cmpgt_epi8(v, lo), _mm256_cmpgt_epi8(hi, v)))) return 1;
    }
    for (; i < n; ++i) if (src[i] >= 'A' && src[i] <= 'Z') return 1;
    return 0;
}

const unsigned char *fold_ascii_view(unsigned char *scratch, const unsigned char *src, size_t n)
{
    if (__builtin_cpu_supports("avx2") && !has_ascii_upper(src, n)) return src;
    fold_ascii_copy(scratch, src, n);
    return scratch;
}

size_t anchor_offset(const unsigned char *pattern, size_t len)
{
    if (len > 32) return 0;
    const char *common = " etaoinshrdlucmfwypvbgkjqxz";
    size_t chosen = 0;
    int best = -1;
    for (size_t i = 0; i < len; ++i) {
        unsigned char b = pattern[i];
        if (b >= 'A' && b <= 'Z') b += 'a' - 'A';
        const char *p = b ? strchr(common, b) : NULL;
        int score = p ? (int)(p - common) : (b > 127 ? 33 : 26);
        if (score >= best) {
            best = score;
            chosen = i;
        }
    }
    size_t second = 0;
    best = -1;
    for (size_t i = 0; i < len; ++i) {
        if (i == chosen) continue;
        const char *p = strchr(common, pattern[i]);
        int score = p ? (int)(p - common) : 26;
        if (score >= best) {
            best = score;
            second = i;
        }
    }
    return chosen | (second << 8);
}

size_t recursive_anchor(const unsigned char *pattern, size_t len)
{
    /* sagrep has one pattern per invocation. All workers share its lifetime. */
    static _Thread_local const unsigned char *last;
    static _Thread_local size_t anchor;
    if (last != pattern) {
        anchor = anchor_offset(pattern, len);
        last = pattern;
    }
    return anchor;
}

const unsigned char *first_text_match(const unsigned char *buf, size_t len,
                                     const unsigned char *pattern, size_t plen, size_t anchor)
{
    if (memchr(pattern, '\n', plen)) return NULL;
    return find_literal(buf, len, pattern, plen, anchor);
}

__attribute__((target("avx2")))
static const unsigned char *find_pairs(const unsigned char *buf, size_t len,
                                        const unsigned char *pattern, size_t plen,
                                        size_t first, size_t second)
{
    size_t positions = len - plen + 1;
    __m256i a = _mm256_set1_epi8(pattern[first]);
    __m256i b = _mm256_set1_epi8(pattern[second]);
    while (positions >= 32) {
        __m256i x = _mm256_loadu_si256((const __m256i *)(buf + first));
        __m256i y = _mm256_loadu_si256((const __m256i *)(buf + second));
        unsigned mask = _mm256_movemask_epi8(_mm256_and_si256(_mm256_cmpeq_epi8(x, a), _mm256_cmpeq_epi8(y, b)));
        while (mask) {
            const unsigned char *candidate = buf + __builtin_ctz(mask);
            if (memcmp(candidate, pattern, plen) == 0) return candidate;
            mask &= mask - 1;
        }
        positions -= 32;
        buf += 32;
    }
    return memmem(buf, positions + plen - 1, pattern, plen);
}

const unsigned char *find_literal(const unsigned char *buf, size_t len,
                                  const unsigned char *pattern, size_t plen,
                                  size_t anchor)
{
    if (len < plen) return NULL;
    if (plen > 32) return memmem(buf, len, pattern, plen);
    size_t second = anchor >> 8;
    anchor &= 255;
    if (len - plen >= 31 && __builtin_cpu_supports("avx2"))
        return find_pairs(buf, len, pattern, plen, anchor, second);
    const unsigned char *cursor = buf + anchor;
    const unsigned char *end = cursor + (len - plen + 1);
    while (cursor < end) {
        const unsigned char *hit = memchr(cursor, pattern[anchor], end - cursor);
        if (!hit) return NULL;
        if (memcmp(hit - anchor, pattern, plen) == 0) return hit - anchor;
        cursor = hit + 1;
    }
    return NULL;
}

__attribute__((target("avx2")))
static long count_pairs(const unsigned char *buf, size_t len,
                        const unsigned char *pattern, size_t plen, size_t anchor)
{
    size_t first = anchor & 255, second = anchor >> 8;
    __m256i a = _mm256_set1_epi8(pattern[first]);
    __m256i b = _mm256_set1_epi8(pattern[second]);
    long hits = 0;
    while (len >= plen + 31) {
        __m256i x = _mm256_loadu_si256((const __m256i *)(buf + first));
        __m256i y = _mm256_loadu_si256((const __m256i *)(buf + second));
        unsigned mask = _mm256_movemask_epi8(_mm256_and_si256(_mm256_cmpeq_epi8(x, a), _mm256_cmpeq_epi8(y, b)));
        size_t step = 32;
        while (mask) {
            const unsigned char *candidate = buf + __builtin_ctz(mask);
            mask &= mask - 1;
            if (memcmp(candidate, pattern, plen)) continue;
            ++hits;
            const unsigned char *after = candidate + plen;
            const unsigned char *nl = memchr(after, '\n', len - (after - buf));
            if (!nl) return hits;
            size_t next = (size_t)(nl + 1 - buf);
            if (next >= 32) { step = next; break; }
            mask &= ~0u << next;
        }
        buf += step;
        len -= step;
    }
    while (len >= plen) {
        const unsigned char *hit = memmem(buf, len, pattern, plen);
        if (!hit) break;
        ++hits;
        const unsigned char *after = hit + plen;
        const unsigned char *nl = memchr(after, '\n', len - (after - buf));
        if (!nl) break;
        len -= (size_t)(nl + 1 - buf);
        buf = nl + 1;
    }
    return hits;
}

/* Reuse the anchor after a hit; a line is counted only once. */
long count_literal_lines(const unsigned char *buf, size_t len,
                         const unsigned char *pattern, size_t plen, size_t anchor)
{
    long hits = 0;
    if (memchr(pattern, '\n', plen)) return 0;
    if (plen <= 32 && __builtin_cpu_supports("avx2"))
        return count_pairs(buf, len, pattern, plen, anchor);
    while (len >= plen) {
        const unsigned char *hit = find_literal(buf, len, pattern, plen, anchor);
        if (!hit) break;
        ++hits;
        const unsigned char *after = hit + plen;
        const unsigned char *nl = memchr(after, '\n', len - (after - buf));
        if (!nl) break;
        len -= (size_t)(nl + 1 - buf);
        buf = nl + 1;
    }
    return hits;
}
void sa_mem_free(void *buf) { free(buf); }
#ifdef SAGREP_ASM
void sa_mem_set(void *buf, unsigned char byte, size_t length) { memset(buf, byte, length); }
#endif

/* Match GNU grep -r's physical traversal and follow explicit operands. */
int path_kind(const char *path, int explicit)
{
    struct stat info;
    int rc = explicit ? stat(path, &info) : lstat(path, &info);
    if (rc < 0) return -1;
    if (S_ISDIR(info.st_mode)) return 1;
    if (explicit || S_ISREG(info.st_mode)) return 0;
    return 2;
}

/* Return 1 for regular files, which can be rewound after NUL detection. */
int is_regular(FILE *file)
{
    struct stat info;
    return fstat(fileno(file), &info) == 0 && S_ISREG(info.st_mode);
}

/* Map small and large regular files without a read/copy pass. Streams,
 * procfs files and mappings that fail use the buffered reader. */
void *map_input(FILE *file, size_t *size)
{
    struct stat info;
    int fd = fileno(file);
    if (fstat(fd, &info) < 0 || !S_ISREG(info.st_mode) || info.st_size <= 0)
        return NULL;
    if (info.st_size <= (off_t)sizeof small_input) {
        size_t length = info.st_size;
        if (pread(fd, small_input, length, 0) == (ssize_t)length) {
            *size = length;
            return small_input;
        }
        return NULL;
    }
    int flags = MAP_PRIVATE;
    if (info.st_size >= 8 * 1024 * 1024 && thread_limit(4) == 1) flags |= MAP_POPULATE;
    void *result = mmap(NULL, info.st_size, PROT_READ, flags, fileno(file), 0);
    if (result == MAP_FAILED) return NULL;
    *size = info.st_size;
    return result;
}

void *map_large_text(FILE *file, size_t *size)
{
    struct stat info;
    if (fstat(fileno(file), &info) != 0 || !S_ISREG(info.st_mode) || info.st_size < 8 * 1024 * 1024) return NULL;
    return map_input(file, size);
}

int release_input(void *buf, size_t size)
{
    return buf == small_input ? 0 : munmap(buf, size);
}

char *next_name(DIR *dir)
{
    errno = 0;
    struct dirent *entry = readdir(dir);
    if (entry) entry_type = entry->d_type;
    return entry ? entry->d_name : NULL;
}

int child_kind(const char *path)
{
    switch (entry_type) {
    case DT_REG: return 0;
    case DT_DIR: return 1;
    case DT_UNKNOWN: return path_kind(path, 0);
    default: return 2;
    }
}

int io_errno(void) { return errno; }

int report_error(const char *path, const char *reason)
{
    fprintf(stderr, "sagrep: %s: %s\n", path, reason ? reason : strerror(errno));
    return 2;
}

int print_number(FILE *out, unsigned long value, int suffix)
{
    return fprintf(out, "%lu%c", value, suffix);
}

int report_binary(const char *path)
{
    return fprintf(stderr, "Binary file %s matches\n", path);
}

FILE *open_input(const char *path) { return fopen(path, "rb"); }
const char *stdin_name(void) { return "(standard input)"; }
int stdin_operand(const char *path) { return strcmp(path, "-") == 0; }
int end_options(const char *arg) { return strcmp(arg, "--") == 0; }
int files_option(const char *arg) { return strcmp(arg, "--files") == 0; }
const char *current_dir(void) { return "."; }
int list_path(FILE *out, const char *path)
{
    flockfile(out);
    int failed = fputs(path, out) == EOF || fputc('\n', out) == EOF;
    funlockfile(out);
    return failed ? report_error(path, NULL) : 0;
}
int list_file_path(FILE *out, const char *path)
{
    return list_path(out, strncmp(path, "./", 2) == 0 ? path + 2 : path);
}
int dot_entry(const char *name) { return strcmp(name, ".") == 0 || strcmp(name, "..") == 0; }
int directory_error(const char *path) { return report_error(path, "Is a directory"); }
int output_error(void) { return report_error("standard output", NULL); }

int option_flag(int option)
{
    switch (option) {
    case 'r': return 1;
    case 'n': return 2;
    case 'i': return 4;
    case 'c': return 8;
    case 'F': return 0;
    case 'l': return 16;
    default: return -1;
    }
}

int usage_error(const char *arg, int kind)
{
    if (kind == 1) fputs("sagrep: empty pattern\n", stderr);
    else if (kind == 2) fprintf(stderr, "sagrep: unsupported option: %s\n", arg);
    else fputs("usage: sagrep [-rnicFl] [--] PATTERN [FILE...]\n       sagrep --files [PATH...]\n", stderr);
    return 2;
}
