// Direct Kissat control using the public C ABI exported by the pinned PySAT build.
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <time.h>

typedef struct kissat kissat;
extern kissat *kissat_init(void);
extern void kissat_add(kissat *, int);
extern int kissat_solve(kissat *);
extern void kissat_release(kissat *);
extern int kissat_set_option(kissat *, const char *, int);

static int64_t now(void) {
  struct timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  return (int64_t)ts.tv_sec * 1000000000 + ts.tv_nsec;
}

// Each instance has two signed literals per clause, followed by an end marker.
// A fresh solver is used even in the solve-only timing.
int64_t measure(const int *flat, int size, int repeats, int only, int *decision) {
  int64_t dt = 0;
  int64_t start = now();
  for (int n = 0; n < repeats; n++) {
    const int *p = flat;
    for (int i = 0; i < size; i++) {
      kissat *s = kissat_init();
      kissat_set_option(s, "quiet", 1);
      while (*p) {
        kissat_add(s, *p++);
        kissat_add(s, *p++);
        kissat_add(s, 0);
      }
      p++;
      int64_t before = only ? now() : 0;
      int code = kissat_solve(s);
      if (only) dt += now() - before;
      kissat_release(s);
      if (code != 10 && code != 20) return -1;
      decision[i] = code == 10;
    }
  }
  return only ? dt : now() - start;
}
