// Fixed-size benchmark domain, 0..10 per bid and at most 128 bids.
// Input and scratch are allocated once before the timed loop.
#include <stddef.h>
#include <stdint.h>

static uint32_t gap(uint32_t x, uint32_t y) { return x > y ? x - y : 0; }

__attribute__((noinline))
static uint64_t settle(const uint32_t *b, size_t n, uint32_t *out, uint32_t *right) {
    uint32_t r = 0, l = 0, busy = 0;
    uint64_t check = 0;
    for (size_t i = n; i-- > 0;) {
        right[i] = r;
        r = gap(b[i], r);
    }
    for (size_t i = 0; i < n; ++i) {
        busy = !busy && b[i] > right[i];
        out[i] = busy ? 1 + l + right[i] : 0;
        check += busy ? out[i] - 1 : 0;
        l = gap(b[i], l);
    }
    return check;
}

uint64_t batch(const uint32_t *in, size_t count, size_t n, size_t loops,
               uint32_t *out, uint32_t *scratch) {
    uint64_t check = 0;
    for (size_t k = 0; k < loops; ++k)
        for (size_t i = 0; i < count; ++i)
            check += settle(in + i*n, n, out + i*n, scratch);
    return check;
}
