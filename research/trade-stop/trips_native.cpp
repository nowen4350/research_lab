// Independent fixed-width control on the small timing inputs only.
// The harness checks bounds before calling. Signed overflow traps in the build.
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <utility>

using I = std::int64_t;
using Plan = std::pair<I, I>;

static I least_index(I a, I b, I k, I u, I v, I n) {
    u += v * (a / b);
    a %= b;
    k %= b;
    const I last = (a * n + k) / b;
    if (!last) return u < 0 ? n : 0;
    const I j = least_index(b, a, b - 1 - k, v, u, last - 1);
    const I cut = (b * j + b - 1 - k) / a;
    const I x = u < 0 ? cut : cut + 1;
    const I y = u < 0 ? n : 0;
    auto price = [&](I i) { return u * i + v * ((a * i + k) / b); };
    return price(x) < price(y) ? x : y;
}

static I ceil_pos(I n, I d) {
    return n <= 0 ? 0 : 1 + (n - 1) / d;
}

// Scan every legal starting count, or solve by integer division.
static Plan delivery(const I* input, bool blocks) {
    const I a = input[0], b = input[1], u = input[2], v = input[3];
    const I t = input[4], xcap = input[5], ycap = input[6], d = input[7];
    I best = -1;
    Plan out{-1, -1};
    auto consider = [&](I i) {
        I j = ceil_pos(d - a * i, b);
        if (i > xcap || j > ycap || i + j > t) return;
        const I price = u * i + v * j;
        if (best < 0 || price < best) {
            out = {i, j};
            best = price;
        }
    };
    if (!blocks) {
        for (I i = 0; i <= std::min(xcap,t); ++i) consider(i);
        return out;
    }
    I lo = ceil_pos(d - b * ycap, a);
    I hi = std::min({t, xcap, d / a});
    if (a > b) lo = std::max(lo, ceil_pos(d - b * t, a - b));
    if (a < b) {
        if (d > b * t) return out;
        hi = std::min(hi, (b * t - d) / (b - a));
    }
    consider(ceil_pos(d, a));
    if (lo <= hi) {
        I step = least_index(a, b, d - a * hi + b - 1, -u, v, hi - lo);
        consider(hi - step);
    }
    return out;
}

// Each loop writes a complete answer vector. The barrier keeps repeated batches.
extern "C" I elapsed(const I* rows, I n, I loops, I blocks, I* plans) {
    using namespace std::chrono;
    const auto begin = steady_clock::now();
    for (I r = 0; r < loops; ++r) {
        for (I i = 0; i < n; ++i) {
            auto [x, y] = delivery(rows + 8*i, blocks);
            plans[2*i] = x;
            plans[2*i+1] = y;
        }
        asm volatile("" : : : "memory");
    }
    return duration_cast<nanoseconds>(steady_clock::now() - begin).count();
}
