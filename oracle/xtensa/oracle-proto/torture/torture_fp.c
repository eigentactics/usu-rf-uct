/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Single-precision FP torture for xtemu.  The same file is built for the host (the reference) and
 * for ESP32-S3 at -O2/-Os/-O0 (run under xtemu, and under Unicorn for the sections it can run).
 *
 * Host reference semantics: x86-64 SSE binary32 with -ffp-contract=off -frounding-math
 * -fno-math-errno, so every operation is one correctly rounded IEEE operation in the current
 * rounding mode.  The target is built with -ffp-contract=off -frounding-math too, and every fused
 * operation is written as __builtin_fmaf: GCC expands that to madd.s/msub.s on the target (also at
 * -O0) and the host computes it exactly, so the two never differ in what is fused.
 *
 * Expected, deliberate differences from the host, removed before hashing:
 *   - NaN bit patterns.  x86 makes 0xffc00000 for an invalid operation and prefers its first
 *     operand's payload; what the S3 does is a silicon question.  Every NaN is hashed as 0x7fc00000.
 *   - fma(0, inf, qNaN): x86 does not raise invalid, the model does.  Its flags are not hashed.
 * Never executed, because C leaves them undefined: float to integer conversions out of range.
 *
 * void torture_fp(uint32_t seed, uint32_t *out, uint32_t mask) writes NOUT digests:
 *   mask bit 0: out[0..6]   nothing that needs the divide / square-root helper instructions
 *   mask bit 1: out[7..11]  division (libgcc __divsf3) and square root (libgcc __ieee754_sqrtf)
 *   mask bits 8..15: how many times the random-operand loops run (0 means once); the loops over
 *   the EDGE table always run in full.
 * Sections that are masked off write 0.  Each section reseeds, so the digests are independent. */
#include <stdint.h>
#ifdef HOST
#include <fenv.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#define SQRTF __builtin_sqrtf
#else
extern float __ieee754_sqrtf(float);      /* what newlib's sqrtf calls; lives in libgcc */
#define SQRTF __ieee754_sqrtf
#endif

#define NOUT 12
#define NOIPA __attribute__((noipa))

static uint32_t rng_state, last_operand, scale = 1;
static uint32_t rng(void) { rng_state ^= rng_state << 13; rng_state ^= rng_state >> 17; rng_state ^= rng_state << 5; return rng_state; }
static void reseed(uint32_t seed, uint32_t salt) { rng_state = seed ^ salt; if (!rng_state) rng_state = salt; last_operand = 0x3f800000; }
static uint32_t mix(uint32_t h, uint32_t v) { h ^= v; h *= 16777619u; return (h << 7) | (h >> 25); }

typedef union { float f; uint32_t u; } fu;
static inline uint32_t bits(float f) { fu x; x.f = f; return x.u; }
static inline float flt(uint32_t u) { fu x; x.u = u; return x.f; }
static inline int is_nan(uint32_t u) { return (u & 0x7fffffffu) > 0x7f800000u; }
static inline uint32_t canon(float f) { uint32_t u = bits(f); return is_nan(u) ? 0x7fc00000u : u; }

static const uint32_t EDGE[] = {
    0x00000000, 0x80000000, 0x3f800000, 0xbf800000, 0x7f800000, 0xff800000,     /* 0, 1, inf */
    0x7fc00000, 0xffc00000, 0x7fc12345, 0x7fa00001, 0xff800001,                 /* quiet and signaling NaNs */
    0x00000001, 0x80000001, 0x007fffff, 0x807fffff, 0x00400000,                 /* denormals */
    0x00800000, 0x80800000, 0x00800001, 0x00ffffff, 0x01000000,                 /* smallest normals */
    0x7f7fffff, 0xff7fffff, 0x7f000000, 0x7e800000,                             /* largest */
    0x3f000000, 0x40000000, 0xc0000000, 0x3f800001, 0x3f7fffff, 0x3f7ffffe, 0x3f800800,
    0x3fc00000, 0x40200000, 0xc0200000, 0x3fe00000, 0x3ea00000, 0xbea00000,     /* 1.5 2.5 -2.5 1.75 0.3125 */
    0x4b800000, 0x4b7fffff, 0x4b000000, 0x4b000001,                             /* 2**24, 2**23 and neighbours */
    0x4f000000, 0xcf000000, 0x4effffff, 0x4f800000, 0x4f7fffff, 0x5f000000,     /* 2**31, 2**32, 2**63 */
    0x3eaaaaab, 0x40490fdb, 0x41200000, 0x3dcccccd, 0x42c80000, 0xc2c80000,     /* 1/3 pi 10 0.1 100 */
    0x33800000, 0x34000000, 0x1e3ce508, 0x60ad78ec,                             /* 2**-24 2**-23 1e-20 1e20 */
};
#define NEDGE ((int)(sizeof EDGE / sizeof EDGE[0]))

/* an operand bit pattern: every class of binary32, weighted towards the interesting ones */
static uint32_t gen(void) {
    uint32_t r = rng(), f = rng(), v;
    switch (r >> 28) {
    case 0: case 1: case 2: v = f; break;                                                   /* any pattern */
    case 3: case 4: case 5: case 6: v = (f & 0x807fffffu) | ((120u + (r & 15u)) << 23); break; /* near 1 */
    case 7: case 8: v = EDGE[(r & 0xffffu) % (uint32_t)NEDGE]; break;
    case 9: v = f & 0x807fffffu; break;                                                     /* denormal */
    case 10: v = (f & 0x807fffffu) | ((1u + (r & 3u)) << 23); break;                        /* smallest normals */
    case 11: v = (f & 0x807fffffu) | ((251u + (r & 3u)) << 23); break;                      /* largest */
    case 12: v = (f & 0x80000000u) | ((127u + (r & 31u)) << 23) | ((f & 0xffu) << 15); break; /* short significands */
    case 13: v = (f & 0x807ff000u) | ((100u + (r & 63u)) << 23); break;
    default: v = last_operand ^ (r & 3u) ^ ((r & 4u) << 29); break;                         /* the previous operand, an ulp or a sign away */
    }
    last_operand = v;
    return v;
}
/* a finite operand of moderate size, for the kernels */
static float gen_moderate(void) { uint32_t r = rng(), f = rng(); return flt((f & 0x807fffffu) | ((122u + (r & 7u)) << 23)); }

/* ---- the operations, one call each so nothing is folded, reordered or merged ---- */
NOIPA static float op_add(float a, float b) { return a + b; }
NOIPA static float op_sub(float a, float b) { return a - b; }
NOIPA static float op_mul(float a, float b) { return a * b; }
NOIPA static float op_div(float a, float b) { return a / b; }
NOIPA static float op_sqrt(float a) { return SQRTF(a); }
NOIPA static float op_fma(float a, float b, float c) { return __builtin_fmaf(a, b, c); }
NOIPA static float op_fnma(float a, float b, float c) { return __builtin_fmaf(-a, b, c); }
NOIPA static float op_fms(float a, float b, float c) { return __builtin_fmaf(a, b, -c); }
NOIPA static float op_fnms(float a, float b, float c) { return -__builtin_fmaf(a, b, c); }
NOIPA static float op_neg(float a) { return -a; }
NOIPA static float op_abs(float a) { return __builtin_fabsf(a); }
NOIPA static float op_i2f(int32_t a) { return (float)a; }
NOIPA static float op_u2f(uint32_t a) { return (float)a; }
/* scaled conversions are written as multiplications by a power of two: float.s/ufloat.s with a scale
 * when optimizing, a mul.s at -O0 (a division would call __divsf3 there; op_i2f_d8 is in the divide section) */
NOIPA static float op_i2f_s1(int32_t a) { return (float)a * 0.5f; }
NOIPA static float op_i2f_s8(int32_t a) { return (float)a * 0.00390625f; }
NOIPA static float op_i2f_s15(int32_t a) { return (float)a * 3.0517578125e-05f; }
NOIPA static float op_u2f_s4(uint32_t a) { return (float)a * 0.0625f; }
NOIPA static float op_u2f_s15(uint32_t a) { return (float)a * 3.0517578125e-05f; }
NOIPA static float op_i2f_d8(int32_t a) { return (float)a / 256.0f; }
NOIPA static int32_t op_f2i(float a) { return (int32_t)a; }
NOIPA static uint32_t op_f2u(float a) { return (uint32_t)a; }
NOIPA static int32_t op_f2i_s3(float a) { return (int32_t)(a * 8.0f); }
NOIPA static int32_t op_f2i_s10(float a) { return (int32_t)(a * 1024.0f); }
NOIPA static uint32_t op_f2u_s4(float a) { return (uint32_t)(a * 16.0f); }
NOIPA static int op_eq(float a, float b) { return a == b; }
NOIPA static int op_ne(float a, float b) { return a != b; }
NOIPA static int op_lt(float a, float b) { return a < b; }
NOIPA static int op_le(float a, float b) { return a <= b; }
NOIPA static int op_gt(float a, float b) { return a > b; }
NOIPA static int op_ge(float a, float b) { return a >= b; }
NOIPA static int op_un(float a, float b) { return __builtin_isunordered(a, b); }
NOIPA static int op_qlt(float a, float b) { return __builtin_isless(a, b); }
NOIPA static int op_qle(float a, float b) { return __builtin_islessequal(a, b); }
NOIPA static int op_qgt(float a, float b) { return __builtin_isgreater(a, b); }
NOIPA static int op_qge(float a, float b) { return __builtin_isgreaterequal(a, b); }
NOIPA static int op_lg(float a, float b) { return __builtin_islessgreater(a, b); }
NOIPA static float sel_lt(float a, float b, float x, float y) { return a < b ? x : y; }
NOIPA static float sel_eq(float a, float b, float x, float y) { return a == b ? x : y; }
NOIPA static float sel_ge(float a, float b, float x, float y) { return a >= b ? x : y; }
NOIPA static int32_t sel_int(float a, float b, int32_t x, int32_t y) { return a <= b ? x : y; }
NOIPA static float sel_nz(int32_t c, float x, float y) { return c ? x : y; }
NOIPA static float sel_z(int32_t c, float x, float y) { return c == 0 ? x : y; }
NOIPA static float sel_neg(int32_t c, float x, float y) { return c < 0 ? x : y; }
NOIPA static float sel_nonneg(int32_t c, float x, float y) { return c >= 0 ? x : y; }
NOIPA static float f_min(float a, float b) { return a < b ? a : b; }
NOIPA static float f_max(float a, float b) { return a > b ? a : b; }
NOIPA static int between(float a, float b, float c) { return a < b && b < c; }
NOIPA static int outside(float a, float b, float c) { return b < a || b > c; }
NOIPA static float clampf(float v, float lo, float hi) { return v < lo ? lo : v > hi ? hi : v; }

/* ---- rounding mode and exception flags: bit 0 inexact, 1 underflow, 2 overflow, 3 divide by zero, 4 invalid ---- */
#ifdef HOST
static void fp_mode(uint32_t rm) { static const int m[4] = {FE_TONEAREST, FE_TOWARDZERO, FE_UPWARD, FE_DOWNWARD}; fesetround(m[rm & 3]); }
static void fp_clear(void) { feclearexcept(FE_ALL_EXCEPT); }
static uint32_t fp_flags(void) {
    int e = fetestexcept(FE_ALL_EXCEPT);
    return (e & FE_INEXACT ? 1u : 0) | (e & FE_UNDERFLOW ? 2u : 0) | (e & FE_OVERFLOW ? 4u : 0) | (e & FE_DIVBYZERO ? 8u : 0) | (e & FE_INVALID ? 16u : 0);
}
#else
NOIPA static void fp_mode(uint32_t rm) { __asm__ volatile ("wur.fcr %0" : : "r"(rm)); }             /* FCR 1:0 = RoundMode, same encoding */
NOIPA static void fp_clear(void) { uint32_t zero = 0; __asm__ volatile ("wur.fsr %0" : : "r"(zero)); }
NOIPA static uint32_t fp_flags(void) { uint32_t v; __asm__ volatile ("rur.fsr %0" : "=r"(v)); return (v >> 7) & 31u; }  /* FSR 11:7 = V Z O U I */
#endif

/* ---- 0: add, sub, mul ---- */
static uint32_t t_arith(void) {
    uint32_t h = 0;
    for (int i = 0; i < NEDGE; i++) for (int j = 0; j < NEDGE; j++) {
        float a = flt(EDGE[i]), b = flt(EDGE[j]);
        h = mix(h, canon(op_add(a, b))); h = mix(h, canon(op_sub(a, b))); h = mix(h, canon(op_mul(a, b)));
    }
    for (uint32_t i = 0; i < 500 * scale; i++) {
        float a = flt(gen()), b = flt(gen());
        h = mix(h, canon(op_add(a, b))); h = mix(h, canon(op_sub(a, b))); h = mix(h, canon(op_mul(a, b)));
    }
    return h;
}
/* ---- 1: fused multiply-add in its four sign forms ---- */
static uint32_t t_fused(void) {
    uint32_t h = 0;
    for (int i = 0; i < NEDGE; i++) for (int j = i % 4; j < NEDGE; j += 4) for (int k = (i + j) % 7; k < NEDGE; k += 7) {
        float a = flt(EDGE[i]), b = flt(EDGE[j]), c = flt(EDGE[k]);
        h = mix(h, canon(op_fma(a, b, c))); h = mix(h, canon(op_fnma(a, b, c)));
    }
    for (uint32_t i = 0; i < 300 * scale; i++) {
        float a = flt(gen()), b = flt(gen()), c = flt(gen());
        if (i & 1) c = op_neg(op_mul(a, b));            /* cancellation: the result is the rounding error of a*b */
        h = mix(h, canon(op_fma(a, b, c))); h = mix(h, canon(op_fnma(a, b, c)));
        h = mix(h, canon(op_fms(a, b, c))); h = mix(h, canon(op_fnms(a, b, c)));
    }
    return h;
}
/* ---- 2: conversions ---- */
static const int32_t IEDGE[] = {0, 1, -1, 2, 3, 255, -256, 32767, -32768, 65535, 16777215, 16777216, 16777217, -16777217, 33554431, 33554433,
                                0x7fffff80, 0x7fffffbf, 0x7fffffc0, 0x7fffffff, (int32_t)0x80000000, (int32_t)0x80000001, 0x12345678, -0x12345678, 1000000007, -99};
#define NIEDGE ((int)(sizeof IEDGE / sizeof IEDGE[0]))
static uint32_t conv_int(uint32_t h, int32_t v) {
    h = mix(h, bits(op_i2f(v))); h = mix(h, bits(op_u2f((uint32_t)v)));
    h = mix(h, bits(op_i2f_s1(v))); h = mix(h, bits(op_i2f_s8(v))); h = mix(h, bits(op_i2f_s15(v)));
    h = mix(h, bits(op_u2f_s4((uint32_t)v))); h = mix(h, bits(op_u2f_s15((uint32_t)v)));
    return h;
}
static uint32_t conv_float(uint32_t h, float a) {
    /* only where C defines the conversion: the truncated value must fit the integer type */
    if (a >= -2147483648.0f && a < 2147483648.0f) h = mix(h, (uint32_t)op_f2i(a));
    if (a > -1.0f && a < 4294967296.0f) h = mix(h, op_f2u(a));
    if (a >= -268435456.0f && a < 268435456.0f) h = mix(h, (uint32_t)op_f2i_s3(a));
    if (a >= -2097152.0f && a < 2097152.0f) h = mix(h, (uint32_t)op_f2i_s10(a));
    if (a > -0.0625f && a < 268435456.0f) h = mix(h, op_f2u_s4(a));
    return h;
}
static uint32_t t_conv(void) {
    uint32_t h = 0;
    for (int i = 0; i < NIEDGE; i++) h = conv_int(h, IEDGE[i]);
    for (uint32_t i = 0; i < 250 * scale; i++) { uint32_t v = rng(), r = rng(); v >>= r & 31u; if (r & 32u) v = 0u - v; h = conv_int(h, (int32_t)v); }
    for (int i = 0; i < NEDGE; i++) h = conv_float(h, flt(EDGE[i]));
    for (uint32_t i = 0; i < 300 * scale; i++) {
        uint32_t r = rng(), f = rng();
        h = conv_float(h, flt((f & 0x807fffffu) | ((110u + (r % 52u)) << 23)));     /* 2**-17 .. 2**34, fractions included */
        h = conv_float(h, flt(gen()));
    }
    return h;
}
/* ---- 3: comparisons, selects, sign operations ---- */
static uint32_t cmp_pair(uint32_t h, float a, float b, float x, float y, int32_t n) {
    uint32_t m = (uint32_t)op_eq(a, b) | (uint32_t)op_ne(a, b) << 1 | (uint32_t)op_lt(a, b) << 2 | (uint32_t)op_le(a, b) << 3
               | (uint32_t)op_gt(a, b) << 4 | (uint32_t)op_ge(a, b) << 5 | (uint32_t)op_un(a, b) << 6 | (uint32_t)op_qlt(a, b) << 7
               | (uint32_t)op_qle(a, b) << 8 | (uint32_t)op_qgt(a, b) << 9 | (uint32_t)op_qge(a, b) << 10 | (uint32_t)op_lg(a, b) << 11
               | (uint32_t)between(a, x, b) << 12 | (uint32_t)outside(a, x, b) << 13;
    h = mix(h, m);
    h = mix(h, bits(sel_lt(a, b, x, y))); h = mix(h, bits(sel_eq(a, b, x, y))); h = mix(h, bits(sel_ge(a, b, x, y)));
    h = mix(h, (uint32_t)sel_int(a, b, n, ~n));
    h = mix(h, bits(sel_nz(n & 3, x, y))); h = mix(h, bits(sel_z(n & 3, x, y))); h = mix(h, bits(sel_neg(n, x, y))); h = mix(h, bits(sel_nonneg(n, x, y)));
    h = mix(h, bits(f_min(a, b))); h = mix(h, bits(f_max(a, b))); h = mix(h, bits(clampf(x, a, b)));
    h = mix(h, bits(op_neg(a))); h = mix(h, bits(op_abs(b)));
    return h;
}
static uint32_t t_compare(void) {
    uint32_t h = 0;
    for (int i = 0; i < NEDGE; i++) for (int j = i % 5; j < NEDGE; j += 5)
        h = cmp_pair(h, flt(EDGE[i]), flt(EDGE[j]), flt(EDGE[(i + j) % NEDGE]), flt(EDGE[(i * 7 + j) % NEDGE]), (int32_t)(i - j));
    for (uint32_t i = 0; i < 150 * scale; i++) { uint32_t a = gen(), b = gen(), x = gen(), y = gen(); h = cmp_pair(h, flt(a), flt(b), flt(x), flt(y), (int32_t)rng()); }
    return h;
}
/* ---- 4: kernels without division: loops over arrays, accumulators, int/float round trips ---- */
#define NV 48
NOIPA static float horner(const float *c, int n, float x) { float r = c[0]; for (int i = 1; i < n; i++) r = r * x + c[i]; return r; }
NOIPA static float horner_fused(const float *c, int n, float x) { float r = c[0]; for (int i = 1; i < n; i++) r = __builtin_fmaf(r, x, c[i]); return r; }
NOIPA static float dot(const float *a, const float *b, int n) { float s = 0.0f; for (int i = 0; i < n; i++) s += a[i] * b[i]; return s; }
NOIPA static void prefix(float *d, const float *s, int n) { float acc = 0.0f; for (int i = 0; i < n; i++) { acc += s[i]; d[i] = acc; } }
NOIPA static void iir(float *y, const float *x, int n, float a, float b) { float state = 0.0f; for (int i = 0; i < n; i++) { state = a * state + b * x[i]; y[i] = state; } }
NOIPA static void mat2(float *r, const float *p, const float *q) {
    r[0] = p[0] * q[0] + p[1] * q[2]; r[1] = p[0] * q[1] + p[1] * q[3]; r[2] = p[2] * q[0] + p[3] * q[2]; r[3] = p[2] * q[1] + p[3] * q[3];
}
NOIPA static float quantize(float x) { return x > -30000.0f && x < 30000.0f ? (float)(int32_t)(x * 64.0f) * 0.015625f : x; }
NOIPA static int count_above(const float *v, int n, float limit) { int c = 0; for (int i = 0; i < n; i++) if (v[i] > limit) c++; return c; }
static uint32_t t_kernels(void) {
    uint32_t h = 0; float a[NV], b[NV], c[NV], m[4], t[4];
    m[0] = m[3] = 1.0f; m[1] = m[2] = 0.0f;          /* element stores: an initializer would call memcpy at -O0 */
    for (uint32_t round = 0; round < 4 * scale; round++) {
        for (int i = 0; i < NV; i++) { a[i] = gen_moderate(); b[i] = gen_moderate(); }
        h = mix(h, bits(horner(a, 12, b[0]))); h = mix(h, bits(horner_fused(a, 12, b[1]))); h = mix(h, bits(dot(a, b, NV)));
        prefix(c, a, NV); iir(a, c, NV, 0.875f, b[2]);
        for (int i = 0; i < NV; i++) { h = mix(h, bits(c[i])); h = mix(h, bits(a[i])); h = mix(h, bits(quantize(b[i]))); }
        mat2(t, m, b + 4); mat2(m, t, b + 8);
        for (int i = 0; i < 4; i++) { h = mix(h, bits(m[i])); m[i] = clampf(m[i], -8.0f, 8.0f); }
        h = mix(h, (uint32_t)count_above(a, NV, b[3]));
    }
    return h;
}
/* ---- 5, 6 and 10, 11: every rounding mode, values and the flags of each single operation ---- */
#define STEP(expr) do { fp_clear(); float r_ = (expr); uint32_t f_ = fp_flags(); *hv = mix(*hv, canon(r_)); *hf = mix(*hf, f_); } while (0)
#define STEPI(expr) do { fp_clear(); uint32_t r_ = (uint32_t)(expr); uint32_t f_ = fp_flags(); *hv = mix(*hv, r_); *hf = mix(*hf, f_); } while (0)
static void modes_basic(uint32_t *hv, uint32_t *hf, float a, float b, float c, int32_t n) {
    uint32_t ua = bits(a), ub = bits(b);
    /* x86 does not raise invalid for 0 * inf + quiet NaN; the model does, so that one case is skipped */
    int inf_zero_nan = is_nan(bits(c)) && (((ua & 0x7fffffffu) == 0x7f800000u && !(ub & 0x7fffffffu)) || ((ub & 0x7fffffffu) == 0x7f800000u && !(ua & 0x7fffffffu)));
    int i_ok = a >= -2147483648.0f && a < 2147483648.0f, u_ok = a > -1.0f && a < 4294967296.0f, s_ok = a >= -2097152.0f && a < 2097152.0f;
    STEP(op_add(a, b)); STEP(op_sub(a, b)); STEP(op_mul(a, b));
    if (!inf_zero_nan) { STEP(op_fma(a, b, c)); STEP(op_fnma(a, b, c)); }
    STEP(op_i2f(n)); STEP(op_u2f((uint32_t)n)); STEP(op_i2f_s8(n)); STEP(op_u2f_s15((uint32_t)n));
    if (i_ok) STEPI(op_f2i(a));
    if (u_ok) STEPI(op_f2u(a));
    if (s_ok) STEPI(op_f2i_s10(a));
    STEPI(op_eq(a, b)); STEPI(op_lt(a, b)); STEPI(op_le(a, b)); STEPI(op_gt(a, b)); STEPI(op_ge(a, b)); STEPI(op_ne(a, b));
    STEPI(op_un(a, b)); STEPI(op_qlt(a, b)); STEPI(op_qge(a, b)); STEPI(op_lg(a, b));
}
static void modes_divsqrt(uint32_t *hv, uint32_t *hf, float a, float b, float c, int32_t n) {
    (void)c; (void)n;
    STEP(op_div(a, b)); STEP(op_div(b, a)); STEP(op_sqrt(a)); STEP(op_sqrt(op_abs(b)));
}
static void t_modes(uint32_t *values, uint32_t *flags, void (*body)(uint32_t *, uint32_t *, float, float, float, int32_t), int step, uint32_t count) {
    uint32_t hv = 0, hf = 0;
    for (uint32_t rm = 0; rm < 4; rm++) {
        fp_mode(rm);
        for (int i = 0; i < NEDGE; i++) for (int j = (i + (int)rm) % step; j < NEDGE; j += step)
            body(&hv, &hf, flt(EDGE[i]), flt(EDGE[j]), flt(EDGE[(i + j) % NEDGE]), IEDGE[(i + j) % NIEDGE]);
        for (uint32_t i = 0; i < count; i++) { uint32_t a = gen(), b = gen(), c = gen(), n = rng(), r = rng(); body(&hv, &hf, flt(a), flt(b), flt(c), (int32_t)n >> (r & 31u)); }
    }
    fp_mode(0); fp_clear();
    *values = hv; *flags = hf;
}
/* ---- 7: division ---- */
static uint32_t t_div(void) {
    uint32_t h = 0;
    for (int i = 0; i < NEDGE; i++) for (int j = 0; j < NEDGE; j++) h = mix(h, canon(op_div(flt(EDGE[i]), flt(EDGE[j]))));
    for (uint32_t i = 0; i < 800 * scale; i++) {
        float a = flt(gen()), b = flt(gen());
        h = mix(h, canon(op_div(a, b)));
        if ((i & 7) == 0) h = mix(h, canon(op_div(op_mul(a, b), b)));       /* quotients at or next to a representable value */
    }
    for (int32_t n = -24; n <= 24; n++) for (int32_t d = 1; d <= 13; d++) h = mix(h, bits(op_div(op_i2f(n), op_i2f(d))));
    for (int i = 0; i < NIEDGE; i++) h = mix(h, bits(op_i2f_d8(IEDGE[i])));
    return h;
}
/* ---- 8: square root ---- */
static uint32_t t_sqrt(void) {
    uint32_t h = 0;
    for (int i = 0; i < NEDGE; i++) h = mix(h, canon(op_sqrt(flt(EDGE[i]))));
    for (uint32_t i = 0; i < 600 * scale; i++) {
        float a = flt(gen());
        h = mix(h, canon(op_sqrt(a)));
        if ((i & 3) == 0) h = mix(h, canon(op_sqrt(op_mul(a, a))));           /* at or next to an exact root */
    }
    for (uint32_t n = 0; n < 300; n++) h = mix(h, bits(op_sqrt(op_u2f(n))));
    for (uint32_t e = 0; e < 255; e++) { h = mix(h, bits(op_sqrt(flt(e << 23)))); h = mix(h, bits(op_sqrt(flt(e << 23 | 0x7fffffu)))); }
    return h;
}
/* ---- 9: kernels with division and square root ---- */
NOIPA static float newton_root(float v) { float x = v > 1.0f ? v : 1.0f; for (int i = 0; i < 12; i++) x = 0.5f * (x + v / x); return x; }
NOIPA static float norm2(const float *v, int n) { return SQRTF(dot(v, v, n)); }
NOIPA static void normalize(float *v, int n) { float len = norm2(v, n); for (int i = 0; i < n; i++) v[i] = v[i] / len; }
NOIPA static float variance(const float *v, int n) { float mean = 0.0f, acc = 0.0f; for (int i = 0; i < n; i++) mean += v[i]; mean = mean / (float)n; for (int i = 0; i < n; i++) { float d = v[i] - mean; acc += d * d; } return acc / (float)(n - 1); }
NOIPA static float continued(float x, int depth) { float r = x; for (int i = depth; i > 0; i--) r = (float)i + x / r; return r; }
static uint32_t t_kernels_div(void) {
    uint32_t h = 0; float a[NV];
    for (uint32_t round = 0; round < 3 * scale; round++) {
        for (int i = 0; i < NV; i++) a[i] = gen_moderate();
        h = mix(h, bits(variance(a, NV))); h = mix(h, bits(norm2(a, NV)));
        h = mix(h, bits(newton_root(op_abs(a[0])))); h = mix(h, bits(op_sqrt(op_abs(a[0])))); h = mix(h, bits(continued(a[1], 9)));
        normalize(a, NV);
        for (int i = 0; i < NV; i++) h = mix(h, bits(a[i]));
        h = mix(h, bits(norm2(a, NV)));
    }
    return h;
}

void torture_fp(uint32_t seed, uint32_t *out, uint32_t mask) {
    for (int i = 0; i < NOUT; i++) out[i] = 0;
    scale = (mask >> 8) & 0xffu ? (mask >> 8) & 0xffu : 1;
    if (mask & 1) {
        reseed(seed, 0x0a11ce01); out[0] = t_arith();
        reseed(seed, 0x0f05ed02); out[1] = t_fused();
        reseed(seed, 0x0c0e7703); out[2] = t_conv();
        reseed(seed, 0x0c0a9a04); out[3] = t_compare();
        reseed(seed, 0x0ce71e05); out[4] = t_kernels();
        reseed(seed, 0x0a0de506); t_modes(&out[5], &out[6], modes_basic, 19, 30 * scale);
    }
    if (mask & 2) {
        reseed(seed, 0x0d171de7); out[7] = t_div();
        reseed(seed, 0x05a47008); out[8] = t_sqrt();
        reseed(seed, 0x0ce7d109); out[9] = t_kernels_div();
        reseed(seed, 0x0a0ded0a); t_modes(&out[10], &out[11], modes_divsqrt, 7, 100 * scale);
    }
}

#ifdef HOST
int main(int argc, char **argv) {
    uint32_t out[NOUT];
    torture_fp(argc > 1 ? (uint32_t)strtoul(argv[1], 0, 0) : 1, out, argc > 2 ? (uint32_t)strtoul(argv[2], 0, 0) : 3);
    for (int i = 0; i < NOUT; i++) printf("%08x%c", out[i], i == NOUT - 1 ? '\n' : ' ');
    return 0;
}
#endif
