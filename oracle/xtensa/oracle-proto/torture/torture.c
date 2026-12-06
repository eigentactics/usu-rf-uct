/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Semantics torture for the xtemu prototype: the same file is built for the host (reference)
 * and for ESP32-S3 (run under xtemu).  Fixed-width types only; no UB; no pointer values hashed. */
#include <stdint.h>
#include <stdarg.h>
#include <stddef.h>

static uint32_t rng_state;
static uint32_t rng(void) { rng_state ^= rng_state << 13; rng_state ^= rng_state >> 17; rng_state ^= rng_state << 5; return rng_state; }
static uint32_t mix(uint32_t h, uint32_t v) { h ^= v; h *= 16777619u; return (h << 7) | (h >> 25); }

/* ---- sha256 ---- */
static const uint32_t K[64] = {
0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
#define ROR(x,n) (((x) >> (n)) | ((x) << (32 - (n))))
static void sha256_block(uint32_t *st, const uint8_t *p) {
    uint32_t w[64], a,b,c,d,e,f,g,h;
    for (int i = 0; i < 16; i++) w[i] = (uint32_t)p[4*i] << 24 | (uint32_t)p[4*i+1] << 16 | (uint32_t)p[4*i+2] << 8 | p[4*i+3];
    for (int i = 16; i < 64; i++) {
        uint32_t s0 = ROR(w[i-15],7) ^ ROR(w[i-15],18) ^ (w[i-15] >> 3), s1 = ROR(w[i-2],17) ^ ROR(w[i-2],19) ^ (w[i-2] >> 10);
        w[i] = w[i-16] + s0 + w[i-7] + s1;
    }
    a=st[0];b=st[1];c=st[2];d=st[3];e=st[4];f=st[5];g=st[6];h=st[7];
    for (int i = 0; i < 64; i++) {
        uint32_t t1 = h + (ROR(e,6) ^ ROR(e,11) ^ ROR(e,25)) + ((e & f) ^ (~e & g)) + K[i] + w[i];
        uint32_t t2 = (ROR(a,2) ^ ROR(a,13) ^ ROR(a,22)) + ((a & b) ^ (a & c) ^ (b & c));
        h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
    }
    st[0]+=a;st[1]+=b;st[2]+=c;st[3]+=d;st[4]+=e;st[5]+=f;st[6]+=g;st[7]+=h;
}
static uint32_t t_sha(void) {
    uint8_t buf[256]; uint32_t st[8] = {0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
    for (int i = 0; i < 256; i++) buf[i] = (uint8_t)rng();
    for (int i = 0; i < 4; i++) sha256_block(st, buf + 64 * i);
    uint32_t h = 0; for (int i = 0; i < 8; i++) h = mix(h, st[i]); return h;
}
/* ---- crc ---- */
static uint32_t t_crc(void) {
    uint32_t crc = ~0u;
    for (int i = 0; i < 300; i++) { crc ^= rng() & 0xff; for (int k = 0; k < 8; k++) crc = (crc >> 1) ^ (0xedb88320u & -(crc & 1)); }
    return ~crc;
}
/* ---- div / mul ---- */
static const int32_t EDGE[] = {0, 1, -1, 2, -2, 3, 7, -7, 255, 256, 32767, -32768, 65535, 65536, 0x7fffffff, (int32_t)0x80000000, 0x12345678, -0x12345678, 1000000007, -99};
#define NE ((int)(sizeof EDGE / sizeof EDGE[0]))
__attribute__((noinline)) static uint32_t divs(int32_t a, int32_t b) { return (uint32_t)(a / b) * 31u + (uint32_t)(a % b); }
__attribute__((noinline)) static uint32_t divu(uint32_t a, uint32_t b) { return (a / b) * 31u + (a % b); }
static uint32_t t_div(void) {
    uint32_t h = 0;
    for (int i = 0; i < NE; i++) for (int j = 0; j < NE; j++) {
        int32_t a = EDGE[i], b = EDGE[j];
        if (b == 0 || (a == (int32_t)0x80000000 && b == -1)) continue;
        h = mix(h, divs(a, b)); h = mix(h, divu((uint32_t)a, (uint32_t)b));
    }
    for (int i = 0; i < 200; i++) { uint32_t a = rng(), b = rng() >> (rng() & 31); if (b > 1) { h = mix(h, divs((int32_t)a, (int32_t)b)); h = mix(h, divu(a, b)); } }
    return h;
}
__attribute__((noinline)) static uint64_t div64(uint64_t a, uint64_t b, int64_t c, int64_t d) { return a / b + a % b + (uint64_t)(c / d) + (uint64_t)(c % d); }
static uint32_t t_div64(void) {
    uint32_t h = 0;
    for (int i = 0; i < 120; i++) {
        uint64_t a = (uint64_t)rng() << 32 | rng(), b = ((uint64_t)rng() << 32 | rng()) >> (rng() % 60);
        int64_t c = (int64_t)((uint64_t)rng() << 32 | rng()), d = (int64_t)((uint64_t)rng() << 32 | rng()) >> (rng() % 60);
        if (b == 0 || d == 0 || d == -1) continue;
        uint64_t r = div64(a, b, c, d); h = mix(h, (uint32_t)r); h = mix(h, (uint32_t)(r >> 32));
    }
    return h;
}
__attribute__((noinline)) static uint32_t mulmix(int32_t a, int32_t b) {
    int64_t s = (int64_t)a * b; uint64_t u = (uint64_t)(uint32_t)a * (uint32_t)b;
    int32_t m16 = (int16_t)a * (int16_t)b; uint32_t u16 = (uint16_t)a * (uint32_t)(uint16_t)b;
    return (uint32_t)(s >> 32) ^ (uint32_t)(u >> 32) * 3u ^ (uint32_t)s * 5u ^ (uint32_t)m16 * 7u ^ u16 * 11u;
}
static uint32_t t_mul(void) {
    uint32_t h = 0;
    for (int i = 0; i < NE; i++) for (int j = 0; j < NE; j++) h = mix(h, mulmix(EDGE[i], EDGE[j]));
    for (int i = 0; i < 300; i++) h = mix(h, mulmix((int32_t)rng(), (int32_t)rng()));
    return h;
}
/* ---- shifts, 64-bit, bitfields, min/max/abs/clamp/sext ---- */
__attribute__((noinline)) static uint32_t shifts(uint32_t a, int32_t b, uint32_t n, uint64_t q) {
    uint32_t r = (a << (n & 31)) ^ (a >> (n & 31)) ^ (uint32_t)(b >> (n & 31));
    uint64_t x = (q << (n & 63)) ^ (q >> ((n >> 6) & 63)) ^ (uint64_t)((int64_t)q >> ((n >> 12) & 63));
    r ^= (a << ((n >> 5) & 31) | a >> ((32 - ((n >> 5) & 31)) & 31));
    return r ^ (uint32_t)x ^ (uint32_t)(x >> 32) ^ (uint32_t)__builtin_clz(a | 1) ^ (uint32_t)__builtin_ctz(a | 0x80000000u) << 8 ^ (uint32_t)__builtin_popcount(a) << 16;
}
struct bits { uint32_t a : 3; int32_t b : 7; uint32_t c : 13; int32_t d : 9; };
__attribute__((noinline)) static uint32_t fields(struct bits *p, uint32_t v) { p->a += v; p->b -= (int32_t)v; p->c ^= v >> 3; p->d += (int32_t)(v >> 7); return (uint32_t)(p->a + p->b * 3 + (int32_t)p->c * 5 + p->d * 7); }
__attribute__((noinline)) static int32_t clampmix(int32_t x, int32_t y) {
    int32_t lo = x < y ? x : y, hi = x > y ? x : y; uint32_t ulo = (uint32_t)x < (uint32_t)y ? (uint32_t)x : (uint32_t)y, uhi = (uint32_t)x > (uint32_t)y ? (uint32_t)x : (uint32_t)y;
    int32_t c = x < -128 ? -128 : x > 127 ? 127 : x, c2 = y < -32768 ? -32768 : y > 32767 ? 32767 : y;
    int32_t ab = x < 0 ? -x : x;
    return lo ^ (hi * 3) ^ (int32_t)(ulo * 5u) ^ (int32_t)(uhi * 7u) ^ (c << 4) ^ (c2 << 9) ^ (int32_t)((uint32_t)ab * 13u) ^ (int8_t)x ^ ((int16_t)y << 3) ^ ((x < y) << 30) ^ (((uint32_t)x < (uint32_t)y) << 29);
}
static uint32_t t_bits(void) {
    uint32_t h = 0; struct bits bf = {1, -3, 77, 100};
    for (int i = 0; i < 400; i++) {
        uint32_t a = rng(), n = rng(); int32_t b = (int32_t)rng(); uint64_t q = (uint64_t)rng() << 32 | rng();
        h = mix(h, shifts(a, b, n, q)); h = mix(h, fields(&bf, a)); h = mix(h, (uint32_t)clampmix((int32_t)a >> (n & 31), b >> ((n >> 8) & 31)));
    }
    for (int i = 0; i < NE; i++) for (int j = 0; j < NE; j++) h = mix(h, (uint32_t)clampmix(EDGE[i], EDGE[j]));
    return h;
}
/* ---- recursion (window overflow / underflow), function pointers, switch tables, alloca, varargs ---- */
__attribute__((noinline)) static uint32_t fib(uint32_t n) { return n < 2 ? n : fib(n - 1) + fib(n - 2); }
__attribute__((noinline)) static uint32_t deep(uint32_t n, uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f, uint32_t g) {
    volatile uint32_t local[5] = {a, b ^ n, c + n, d * 3, e};
    if (n == 0) return a ^ b ^ c ^ d ^ e ^ f ^ g;
    uint32_t r = deep(n - 1, b + local[0], c ^ local[1], d + local[2], e ^ local[3], f + local[4], g * 5 + n, a);
    return r * 31 + local[n % 5] + f;   /* uses values that must survive the nested call */
}
__attribute__((noinline)) static uint32_t ack(uint32_t m, uint32_t n) { return m == 0 ? n + 1 : n == 0 ? ack(m - 1, 1) : ack(m - 1, ack(m, n - 1)); }
typedef int32_t (*cmp_fn)(const void *, const void *);
static int32_t cmp_up(const void *a, const void *b) { int32_t x = *(const int32_t *)a, y = *(const int32_t *)b; return (x > y) - (x < y); }
static int32_t cmp_mod(const void *a, const void *b) { int32_t x = *(const int32_t *)a % 97, y = *(const int32_t *)b % 97; return (x > y) - (x < y); }
__attribute__((noinline)) static void isort(int32_t *v, int n, cmp_fn cmp) { for (int i = 1; i < n; i++) { int32_t x = v[i]; int j = i; while (j > 0 && cmp(&v[j-1], &x) > 0) { v[j] = v[j-1]; j--; } v[j] = x; } }
__attribute__((noinline)) static uint32_t sw(uint32_t k, uint32_t x) {
    switch (k) { case 0: return x + 1; case 1: return x * 3; case 2: return x ^ 0x55; case 3: return x >> 3; case 4: return x << 5; case 5: return ~x; case 6: return x - 77;
                 case 7: return x | 0xf0; case 8: return x & 0x3c3c; case 9: return x * x; case 10: return x / 3; case 11: return x % 7; default: return k; }
}
__attribute__((noinline)) static uint32_t vsum(int n, ...) {
    va_list ap; va_start(ap, n); uint32_t h = 0;
    for (int i = 0; i < n; i++) { if (i & 1) { uint64_t v = va_arg(ap, uint64_t); h = mix(h, (uint32_t)v ^ (uint32_t)(v >> 32)); } else h = mix(h, va_arg(ap, uint32_t)); }
    va_end(ap); return h;
}
__attribute__((noinline)) static uint32_t vla(uint32_t n, uint32_t seed) {
    uint16_t buf[n + 1]; uint32_t h = seed;
    for (uint32_t i = 0; i <= n; i++) buf[i] = (uint16_t)(seed * (i + 3));
    if (n > 4) h ^= vla(n / 2, seed + 1);
    for (uint32_t i = 0; i <= n; i++) h = mix(h, buf[i]);
    return h;
}
__attribute__((noinline)) static void copy8(uint8_t *d, const uint8_t *s, uint32_t n) { for (uint32_t i = 0; i < n; i++) d[i] = s[i] ^ (uint8_t)i; }
__attribute__((noinline)) static uint32_t sum16(const int16_t *p, uint32_t n) { int32_t a = 0; for (uint32_t i = 0; i < n; i++) a += p[i]; return (uint32_t)a; }
static uint32_t t_flow(void) {
    uint32_t h = fib(17);
    h = mix(h, deep(90, 1, 2, 3, 4, 5, 6, 7)); h = mix(h, ack(2, 3));
    int32_t v[40]; for (int i = 0; i < 40; i++) v[i] = (int32_t)rng() >> 8;
    isort(v, 40, cmp_up); for (int i = 0; i < 40; i++) h = mix(h, (uint32_t)v[i]);
    isort(v, 40, cmp_mod); for (int i = 0; i < 40; i++) h = mix(h, (uint32_t)v[i]);
    for (uint32_t k = 0; k < 15; k++) h = mix(h, sw(k, rng()));
    h = mix(h, vsum(7, 11u, 0x1122334455667788ull, 13u, 0x99aabbccddeeff00ull, 17u, 0x0123456789abcdefull, 19u));
    h = mix(h, vla(60, 0x1234));
    uint8_t a[70], b[70]; for (int i = 0; i < 70; i++) a[i] = (uint8_t)rng();
    copy8(b, a, 70); for (int i = 0; i < 70; i++) h = mix(h, b[i]);
    int16_t s[33]; for (int i = 0; i < 33; i++) s[i] = (int16_t)rng();
    for (uint32_t n = 0; n < 33; n += 4) h = mix(h, sum16(s, n));
    return h;
}

/* ---- patterns that draw addx8, subx2, movltz, movgez, bnone, bany, bbsi, bltz from GCC ---- */
__attribute__((noinline)) static uint32_t pat(uint32_t a, uint32_t b, int32_t c, uint32_t *v) {
    uint32_t r = a + b * 8;            /* addx8 */
    r ^= b * 2 - a;                    /* subx2 */
    r += c < 0 ? a : b;                /* movltz / movgez */
    r ^= c >= 0 ? b * 3 : a * 5;
    if (!(a & b)) r += 0x1111;         /* bnone */
    if (a & b) v[0] += r;              /* bany */
    if (a & 0x2000000) v[1] ^= r;      /* bbsi */
    if (c < 0) v[2] -= r;              /* bltz */
    if ((a & 0xff00) == 0xff00) v[3] += 7;  /* ball / bnall */
    return r;
}
static uint32_t t_pat(void) {
    uint32_t h = 0, v[4] = {1, 2, 3, 4};
    for (int i = 0; i < 300; i++) { uint32_t a = rng(), b = rng() & rng(); h = mix(h, pat(a, i % 7 ? b : ~a, (int32_t)rng(), v)); }
    for (int i = 0; i < NE; i++) for (int j = 0; j < NE; j++) h = mix(h, pat((uint32_t)EDGE[i], (uint32_t)EDGE[j], EDGE[(i + j) % NE], v));
    return mix(mix(mix(mix(h, v[0]), v[1]), v[2]), v[3]);
}

void torture(uint32_t seed, uint32_t *out) {
    rng_state = seed | 1;
    out[0] = t_sha(); out[1] = t_crc(); out[2] = t_div(); out[3] = t_div64(); out[4] = t_mul(); out[5] = t_bits(); out[6] = t_flow() ^ t_pat();
}
#ifdef HOST
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) { uint32_t out[7]; torture((uint32_t)strtoul(argv[1], 0, 0), out); for (int i = 0; i < 7; i++) printf("%08x%c", out[i], i == 6 ? '\n' : ' '); return 0; }
#endif
#if !defined(HOST) && !defined(TORTURE_NO_LIBC)   /* the silicon app links real libc */
__attribute__((optimize("no-tree-loop-distribute-patterns"))) void *memcpy(void *d, const void *s, size_t n) { uint8_t *p = d; const uint8_t *q = s; while (n--) *p++ = *q++; return d; }
__attribute__((optimize("no-tree-loop-distribute-patterns"))) void *memset(void *d, int c, size_t n) { uint8_t *p = d; while (n--) *p++ = (uint8_t)c; return d; }
#endif
