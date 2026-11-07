#define _GNU_SOURCE
#include <stdio.h>
#include <time.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <errno.h>

static double read_clock(clockid_t id, int direct) {
    struct timespec t;
    int rc = direct ? syscall(SYS_clock_gettime, id, &t) : clock_gettime(id, &t);
    if (rc) { fprintf(stderr,"clock %d failed: errno %d\n",id,errno); return -1; }
    return t.tv_sec + t.tv_nsec / 1000000000.0;
}
int main(void) {
    double mono=read_clock(CLOCK_MONOTONIC,0), direct=read_clock(CLOCK_MONOTONIC,1);
    double boot=read_clock(CLOCK_BOOTTIME,0), boot_direct=read_clock(CLOCK_BOOTTIME,1);
    double raw=read_clock(CLOCK_MONOTONIC_RAW,0), coarse=read_clock(CLOCK_MONOTONIC_COARSE,0);
    double wall=read_clock(CLOCK_REALTIME,0);
    struct timespec delay={1,200000000};
    while (nanosleep(&delay,&delay) && errno==EINTR) {}
    double after=read_clock(CLOCK_MONOTONIC,0), wall_after=read_clock(CLOCK_REALTIME,0);
    printf("{\"monotonic\":%.6f,\"monotonic_syscall\":%.6f,\"boottime\":%.6f,"
           "\"boottime_syscall\":%.6f,\"raw\":%.6f,\"coarse\":%.6f,\"realtime\":%.6f,"
           "\"sleep_mono_delta\":%.6f,\"sleep_wall_delta\":%.6f}\n",
           mono,direct,boot,boot_direct,raw,coarse,wall,after-mono,wall_after-wall);
    return (mono<0 || boot<0 || raw<0 || after-mono<1.1 || after-mono>5.0) ? 1 : 0;
}
