/* Same host and external loop for binary64 solvers and integer test.
   All input generation is outside the timed portion. No fast-math. */
#include <math.h>
#include <stdint.h>
#include <stddef.h>

struct instance { uint32_t m, u, w; };

static double slope(double x, double rate) { return -rate*x*x; }

static double integrate(double x, double rate, unsigned steps) {
    const double h = 1.0/steps;
    for (unsigned i = 0; i < steps; ++i) {
        double a = slope(x, rate);
        double b = slope(x + h*a/2, rate);
        double c = slope(x + h*b/2, rate);
        double d = slope(x + h*c, rate);
        x += h*(a + 2*b + 2*c + d)/6;
    }
    return x;
}

static int once(struct instance p, int method, double *out) {
    if (method < 0) {
        *out = 0;
        return p.w*(256+p.m*p.u) <= p.m*256;
    }
    double x = p.m, d = p.u/256.0;
    *out = method ? integrate(x, d, method) : x/(1+d*x);
    return p.w <= *out;
}

/* Values and bits are independently checked in Python before timing. */
void evaluate(const struct instance *ps, size_t n, int method,
              double *xs, int *bits) {
    for (size_t i = 0; i < n; ++i) bits[i] = once(ps[i],method,xs+i);
}

/* Return the sum so that decisions cannot be dropped. */
uint64_t count(const struct instance *ps, size_t n, int method, size_t repeats) {
    uint64_t sum = 0;
    for (size_t r = 0; r < repeats; ++r)
        for (size_t i = 0; i < n; ++i) {
            double x;
            sum += once(ps[i],method,&x);
        }
    return sum;
}
