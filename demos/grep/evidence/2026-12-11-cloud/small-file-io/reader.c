/* Diagnostic only, for the self-generated 100 x 50 tiny-file fixture. Not sagrep.
 * Both modes call the same worker and use the same memory/barriers, CPU IDs,
 * work partition, input bytes, complete read/EOF/close and match validation. */
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

enum { MAX_W = 8, DIRS = 100, SMALL_BUF = 65536 };
struct stats { uint64_t files, bytes, hits, elapsed, user_us, sys_us, nvcsw, nivcsw; int fail; };
struct group { pthread_barrier_t ready, go, done; struct stats result[MAX_W]; };
struct arg { struct group *group; unsigned worker, workers; };
static uint64_t clock_ns(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec; }
static uint64_t us(struct timeval t) { return (uint64_t)t.tv_sec*1000000u+(uint64_t)t.tv_usec; }
static int pin(unsigned id) { cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(id,&cpus); return sched_setaffinity(0,sizeof cpus,&cpus); }

static int scan_dir(unsigned index, unsigned char *buf, struct stats *s) {
    char directory[32]; snprintf(directory,sizeof directory,"dir-%03u",index);
    DIR *d=opendir(directory); if (!d) return 1;
    int error=0;
    for (;;) {
        errno=0; struct dirent *e=readdir(d);
        if (!e) { if (errno) error=1; break; }
        if (!strcmp(e->d_name,".") || !strcmp(e->d_name,"..")) continue;
        int fd=openat(dirfd(d),e->d_name,O_RDONLY|O_CLOEXEC|O_NONBLOCK);
        if (fd<0) { error=1; break; }
        size_t n=0;
        while (n<SMALL_BUF) {
            ssize_t r=read(fd,buf+n,SMALL_BUF-n);
            if (r<0 && errno==EINTR) continue;
            if (r<0) { error=1; break; }
            if (!r) break;
            n+=(size_t)r;
        }
        if (close(fd) || n==SMALL_BUF) error=1;
        if (error) break;
        ++s->files; s->bytes+=n;
        s->hits+=memmem(buf,n,"allocator",9)!=NULL;
    }
    if (closedir(d)) error=1;
    return error;
}
static void *worker(void *opaque) {
    struct arg a=*(struct arg *)opaque;
    struct group *g=a.group;
    struct stats s={0};
    unsigned char buf[SMALL_BUF];
    if (pin(a.worker)) s.fail=1;
    /* Resolve libc and touch the working set outside the measured worker region. */
    memset(buf,0,sizeof buf); struct stats dummy={0};
    if (scan_dir(a.worker,buf,&dummy) || dummy.files!=50) s.fail=1;
    pthread_barrier_wait(&g->ready);
    pthread_barrier_wait(&g->go);
    struct rusage before,after; getrusage(RUSAGE_THREAD,&before);
    uint64_t start=clock_ns();
    if (!s.fail) for (unsigned i=a.worker;i<DIRS;i+=a.workers)
        if (scan_dir(i,buf,&s)) { s.fail=1; break; }
    s.elapsed=clock_ns()-start; getrusage(RUSAGE_THREAD,&after);
    s.user_us=us(after.ru_utime)-us(before.ru_utime); s.sys_us=us(after.ru_stime)-us(before.ru_stime);
    s.nvcsw=after.ru_nvcsw-before.ru_nvcsw; s.nivcsw=after.ru_nivcsw-before.ru_nivcsw;
    g->result[a.worker]=s;
    pthread_barrier_wait(&g->done);
    return NULL;
}
static pid_t reap(pid_t pid,int *status) {
    pid_t result;
    do {result=waitpid(pid,status,0);} while (result<0 && errno==EINTR);
    return result;
}
int main(int argc,char **argv) {
    if (argc!=4 || (strcmp(argv[1],"threads") && strcmp(argv[1],"processes"))) return 2;
    unsigned n=(unsigned)atoi(argv[2]); if ((n!=1 && n!=8) || chdir(argv[3]) || pin(8)) return 2;
    struct group *g=mmap(NULL,sizeof *g,PROT_READ|PROT_WRITE,MAP_ANONYMOUS|MAP_SHARED,-1,0);
    if (g==MAP_FAILED) return 2;
    pthread_barrierattr_t attr;
    if (pthread_barrierattr_init(&attr) || pthread_barrierattr_setpshared(&attr,PTHREAD_PROCESS_SHARED) ||
        pthread_barrier_init(&g->ready,&attr,n+1) || pthread_barrier_init(&g->go,&attr,n+1) ||
        pthread_barrier_init(&g->done,&attr,n+1)) return 2;
    int proc=!strcmp(argv[1],"processes");
    struct arg a[MAX_W];pthread_t th[MAX_W];pid_t kids[MAX_W]={0};
    for (unsigned i=0;i<n;++i) {
        a[i]=(struct arg){g,i,n};
        if (proc) {
            pid_t pid=fork();
            if (!pid) { worker(&a[i]); _exit(0); }
            if(pid<0) {
                /* Only children created by this diagnostic. Never leave a
                 * partial group blocked at a barrier after failed creation. */
                for(unsigned k=0;k<i;++k) if(kids[k]>0) (void)kill(kids[k],SIGTERM);
                for(unsigned k=0;k<i;++k) if(kids[k]>0) { int ignored; (void)reap(kids[k],&ignored); }
                return 2;
            }
            kids[i]=pid;
        } else if (pthread_create(&th[i],NULL,worker,&a[i])) return 2;
    }
    pthread_barrier_wait(&g->ready);
    uint64_t start=clock_ns();pthread_barrier_wait(&g->go);pthread_barrier_wait(&g->done);uint64_t elapsed=clock_ns()-start;
    struct stats sum={0}; uint64_t min=UINT64_MAX,max=0;
    for (unsigned i=0;i<n;++i) {
        if (proc) { int status=0; if (reap(kids[i],&status)<0 || !WIFEXITED(status) || WEXITSTATUS(status))return 2; }
        else if(pthread_join(th[i],NULL))return 2;
        struct stats q=g->result[i];if(q.fail)return 2;
        sum.files+=q.files;sum.bytes+=q.bytes;sum.hits+=q.hits;sum.user_us+=q.user_us;sum.sys_us+=q.sys_us;
        sum.nvcsw+=q.nvcsw;sum.nivcsw+=q.nivcsw;
        if(q.elapsed<min)min=q.elapsed;
        if(q.elapsed>max)max=q.elapsed;
    }
    if (sum.files!=5000 || sum.bytes!=4433000 || sum.hits!=1000) return 2;
    printf("%llu %llu %llu %llu %llu %llu %llu %llu %llu %llu\n",(unsigned long long)elapsed,
      (unsigned long long)sum.files,(unsigned long long)sum.bytes,(unsigned long long)sum.hits,(unsigned long long)sum.user_us,
      (unsigned long long)sum.sys_us,(unsigned long long)sum.nvcsw,(unsigned long long)sum.nivcsw,(unsigned long long)min,(unsigned long long)max);
    pthread_barrier_destroy(&g->done);pthread_barrier_destroy(&g->go);pthread_barrier_destroy(&g->ready);
    pthread_barrierattr_destroy(&attr);munmap(g,sizeof *g); return 0;
}
