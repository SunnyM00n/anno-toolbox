/* util.h's values that must come out the same on every machine: the per-area draws and their game salt, the
   locale-free number reader and the trigonometry of the simulation. Pure. */
#include "util.h"
#include <math.h>

/* the per-area draws (util.h): splitmix64 over the packed inputs, the range by a 64-bit product */
static unsigned long long mix64(unsigned long long z) {
    z += 0x9e3779b97f4a7c15ULL;
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

/* The game salt (util.h): a game-wide value every draw mixes in; 0 mixes in nothing, the draws of before. */
static volatile uint32_t s_salt;
static volatile int s_salt_state;
static uint32_t s_salt_session; /* the session the forming salt came from */

uint32_t hlib_rng_salt(void) { return s_salt; }
int hlib_rng_salt_state(void) { return s_salt_state; }

uint32_t hlib_rng_salt_of(uint32_t map_seed, uint32_t session) {
    return (uint32_t)(mix64(((unsigned long long)map_seed << 32) | session) >> 32);
}

int hlib_rng_salt_from_map(uint32_t map_seed, uint32_t session, int sessions_alive) {
    if (s_salt_state == HLIB_SALT_RUNNING && !sessions_alive) s_salt_state = HLIB_SALT_NONE; /* a game over nobody saw */
    if (s_salt_state == HLIB_SALT_RUNNING) return 0;
    if (s_salt_state == HLIB_SALT_FORMING && session > s_salt_session) return 0;
    s_salt = hlib_rng_salt_of(map_seed, session);
    s_salt_session = session;
    s_salt_state = HLIB_SALT_FORMING;
    return 1;
}

int hlib_rng_salt_restore(uint32_t salt, int present) {
    if (!present && s_salt_state != HLIB_SALT_NONE) return 0; /* another session of this load had the block */
    int news = s_salt_state == HLIB_SALT_NONE || s_salt != (present ? salt : 0);
    s_salt = present ? salt : 0;
    s_salt_state = HLIB_SALT_RUNNING;
    return news;
}

void hlib_rng_salt_running(void) {
    if (s_salt_state == HLIB_SALT_FORMING) s_salt_state = HLIB_SALT_RUNNING;
}

void hlib_rng_salt_clear(void) {
    s_salt = 0;
    s_salt_session = 0;
    s_salt_state = HLIB_SALT_NONE;
}

/* marks the salt as the draws' own input to the mix. Never change it: a saved game's draws depend on it. */
#define SALT_TAG 0x2070b1a5ULL

uint32_t hlib_rng_mix(uint32_t area, uint32_t stream, long long time, uint32_t idx, uint32_t upper) {
    if (upper <= 1) return 0;
    uint32_t salt = s_salt;
    unsigned long long h = mix64(((unsigned long long)area << 32) | stream);
    if (salt) h = mix64(h ^ mix64(SALT_TAG << 32 | salt));
    h = mix64(h ^ (unsigned long long)time);
    h = mix64(h ^ idx);
    return (uint32_t)(((h >> 32) * (unsigned long long)upper) >> 32);
}

uint32_t hlib_rng_draw(HlibRngCursor *c, uint32_t area, uint32_t stream, long long time, uint32_t upper) {
    if (c->time != time) c->time = time, c->idx = 0;
    return hlib_rng_mix(area, stream, time, c->idx++, upper);
}

/* Numbers from the mods' text: a decimal point always, whatever locale any thread set. Up to 19 significant
   digits as an integer, then one exact power of ten when it fits (correctly rounded), otherwise a fixed
   product; either way the same bits on every machine. */
static const double k_pow10[23] = {1e0,  1e1,  1e2,  1e3,  1e4,  1e5,  1e6,  1e7,  1e8,  1e9,  1e10, 1e11,
                                   1e12, 1e13, 1e14, 1e15, 1e16, 1e17, 1e18, 1e19, 1e20, 1e21, 1e22};

double hlib_strtod(const char *s, const char **end) {
    const char *p = s;
    unsigned long long m = 0;
    int exp = 0, digits = 0, neg = 0;
    if (end) *end = s;
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
    if (*p == '-' || *p == '+') neg = *p++ == '-';
    for (; *p >= '0' && *p <= '9'; p++, digits++)
        if (m < 1000000000000000000ULL) m = m * 10 + (unsigned)(*p - '0');
        else exp++;
    if (*p == '.')
        for (p++; *p >= '0' && *p <= '9'; p++, digits++)
            if (m < 1000000000000000000ULL) m = m * 10 + (unsigned)(*p - '0'), exp--;
    if (!digits) return 0.0;
    if (*p == 'e' || *p == 'E') {
        const char *q = p + 1;
        int eneg = 0, e = 0, any = 0;
        if (*q == '-' || *q == '+') eneg = *q++ == '-';
        for (; *q >= '0' && *q <= '9'; q++, any = 1)
            if (e < 10000) e = e * 10 + (*q - '0');
        if (any) exp += eneg ? -e : e, p = q;
    }
    if (end) *end = p;
    double v = (double)m;
    if (m == 0) return neg ? -0.0 : 0.0;
    if (exp > 0) {
        for (; exp > 22 && v < 1e300; exp -= 22) v *= k_pow10[22];
        v *= exp > 22 ? 1e300 * 1e300 : k_pow10[exp];
    } else if (exp < 0) {
        for (; exp < -22 && v > 1e-300; exp += 22) v /= k_pow10[22];
        v /= exp < -22 ? 1e300 : k_pow10[-exp];
    }
    return neg ? -v : v;
}

double hlib_atof(const char *s) { return hlib_strtod(s, NULL); }

/* Trigonometry for values the simulation keeps (tree positions, range overlaps): additions and products only,
   so every peer computes the same bits; the C library's versions may pick a different code path per CPU. */
#define HLIB_PI 3.14159265358979323846
static double sin_core(double x) { /* |x| <= pi/4 */
    double x2 = x * x;
    return x * (1 + x2 * (-1.0 / 6 + x2 * (1.0 / 120 + x2 * (-1.0 / 5040 + x2 * (1.0 / 362880 +
              x2 * (-1.0 / 39916800 + x2 * (1.0 / 6227020800.0 + x2 * (-1.0 / 1307674368000.0))))))));
}
static double cos_core(double x) {
    double x2 = x * x;
    return 1 + x2 * (-0.5 + x2 * (1.0 / 24 + x2 * (-1.0 / 720 + x2 * (1.0 / 40320 + x2 * (-1.0 / 3628800 +
              x2 * (1.0 / 479001600 + x2 * (-1.0 / 87178291200.0 + x2 * (1.0 / 20922789888000.0))))))));
}

/* x as k * pi/2 + r, |r| <= pi/4; pi/2 in three parts keeps r exact enough for the angles we meet */
static double reduce(double x, int *quadrant) {
    const double p1 = 1.5707963267341256, p2 = 6.077100506303966e-11, p3 = 2.0222662487959506e-21;
    double k = x * (2 / HLIB_PI);
    long long n = (long long)(k < 0 ? k - 0.5 : k + 0.5);
    double fn = (double)n;
    *quadrant = (int)(n & 3);
    return ((x - fn * p1) - fn * p2) - fn * p3;
}

double hlib_sin(double x) {
    int q;
    double r = reduce(x, &q);
    return q == 0 ? sin_core(r) : q == 1 ? cos_core(r) : q == 2 ? -sin_core(r) : -cos_core(r);
}

double hlib_cos(double x) {
    int q;
    double r = reduce(x, &q);
    return q == 0 ? cos_core(r) : q == 1 ? -sin_core(r) : q == 2 ? -cos_core(r) : sin_core(r);
}

static double atan_small(double t) { /* |t| <= 2 - sqrt(3) */
    double t2 = t * t, sum = 0;
    for (int k = 27; k >= 1; k -= 2) sum = 1.0 / k - t2 * sum;
    return t * sum;
}

static double atan_pos(double t) { /* t >= 0 */
    const double sqrt3 = 1.7320508075688772, tan15 = 0.2679491924311228;
    int inv = t > 1;
    if (inv) t = 1 / t;
    double a = t > tan15 ? HLIB_PI / 6 + atan_small((sqrt3 * t - 1) / (sqrt3 + t)) : atan_small(t);
    return inv ? HLIB_PI / 2 - a : a;
}

double hlib_acos(double x) {
    if (!(x > -1)) return HLIB_PI; /* also NaN: the far side, never a NaN into the simulation */
    if (x >= 1) return 0;
    return 2 * atan_pos(sqrt((1 - x) / (1 + x))); /* sqrt is exact (IEEE) on every machine */
}
