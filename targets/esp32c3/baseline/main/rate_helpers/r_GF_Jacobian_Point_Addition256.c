/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t ecc_Jacobian_InfinityPoint256[];
extern void **r_modules_funcs_p;

/* Use the external routines even when the copy or fill size is constant. */
extern void *external_memset(void *, int, size_t) __asm__("memset");
extern void *external_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t word32 __attribute__((__may_alias__));
typedef uint16_t word16 __attribute__((__may_alias__));

enum {
    COORD_SIZE = 44,
    COORD_BYTES = 34,
    SLOT_DOUBLE = 908 / 4,
    SLOT_SCALE = 920 / 4,
    SLOT_MUL = 924 / 4,
    SLOT_NE = 932 / 4,
    SLOT_SUB = 944 / 4
};

typedef void (*double_fn)(const void *, void *);
typedef void (*scale_fn)(const void *, uint32_t, void *);
typedef void (*binary_fn)(const void *, const void *, void *);
typedef uint32_t (*compare_fn)(const void *, const void *);

#define POINT_DOUBLE(p, d) \
    ((double_fn)r_modules_funcs_p[SLOT_DOUBLE])((p), (d))
#define SCALE(a, n, d) \
    ((scale_fn)r_modules_funcs_p[SLOT_SCALE])((a), (n), (d))
#define MUL(a, b, d) \
    ((binary_fn)r_modules_funcs_p[SLOT_MUL])((a), (b), (d))
#define NE(a, b) \
    ((compare_fn)r_modules_funcs_p[SLOT_NE])((a), (b))
#define SUB(a, b, d) \
    ((binary_fn)r_modules_funcs_p[SLOT_SUB])((a), (b), (d))

static void clear_coord(unsigned char *d)
{
    external_memset(d, 0, COORD_BYTES);
    *(word32 *)(d + 36) = 0;
    *(word32 *)(d + 40) = 0;
}

static void copy_point(unsigned char *d, const unsigned char *s)
{
    for (size_t i = 0; i < 3; ++i) {
        size_t off = i * COORD_SIZE;
        external_memcpy(d + off, s + off, COORD_BYTES);
        *(word32 *)(d + off + 36) = *(const word32 *)(s + off + 36);
        *(word32 *)(d + off + 40) = *(const word32 *)(s + off + 40);
    }
}

static int is_infinity(const unsigned char *p)
{
    const unsigned char *inf = ecc_Jacobian_InfinityPoint256;

    return NE(p, inf) == 0
        && NE(p + COORD_SIZE, inf + COORD_SIZE) == 0
        && NE(p + 2 * COORD_SIZE, inf + 2 * COORD_SIZE) == 0;
}

uint32_t r_GF_Jacobian_Point_Addition256(uint32_t p_addr,
                                        uint32_t q_addr,
                                        void *out)
{
    const unsigned char *p = (const unsigned char *)(uintptr_t)p_addr;
    const unsigned char *q = (const unsigned char *)(uintptr_t)q_addr;
    const unsigned char *py = p + COORD_SIZE;
    const unsigned char *pz = p + 2 * COORD_SIZE;
    const unsigned char *qy = q + COORD_SIZE;
    const unsigned char *qz = q + 2 * COORD_SIZE;
    const unsigned char *inf = ecc_Jacobian_InfinityPoint256;
    unsigned char *rx = out;
    unsigned char *ry = rx + COORD_SIZE;
    unsigned char *rz = rx + 2 * COORD_SIZE;

    /* Temporaries named for their offsets in the original stack frame. */
    _Alignas(uint32_t) unsigned char t[12][COORD_SIZE];
    _Alignas(uint32_t) unsigned char work[3][COORD_SIZE];
    unsigned char *t12  = t[0], *t56  = t[1], *t100 = t[2];
    unsigned char *t144 = t[3], *t188 = t[4], *t232 = t[5];
    unsigned char *t276 = t[6], *t320 = t[7], *t364 = t[8];
    unsigned char *t408 = t[9], *t452 = t[10], *t496 = t[11];
    unsigned char *t540 = work[0], *t584 = work[1], *t628 = work[2];

    clear_coord(rx);
    clear_coord(ry);
    clear_coord(rz);
    for (size_t i = 0; i < 12; ++i)
        clear_coord(t[i]);

    if (is_infinity(p)) {
        copy_point(rx, is_infinity(q) ? inf : q);
        return 0;
    }
    if (is_infinity(q)) {
        copy_point(rx, p);
        return 0;
    }

    if (NE(q, p) == 0) {
        if (NE(qy, py) != 0 ||
            (*(const word32 *)(qy + 36) <= 1 &&
             *(const word16 *)(qy + 32) == 0)) {
            copy_point(rx, inf);
            return 0;
        }
    }

    MUL(qy, pz, t12);
    MUL(py, qz, t56);
    MUL(q, pz, t100);
    MUL(p, qz, t144);

    if (NE(t100, t144) == 0) {
        if (NE(t12, t56) != 0)
            copy_point(rx, inf);
        else
            POINT_DOUBLE(p, rx);
        return 0;
    }

    SUB(t12, t56, t188);
    SUB(t100, t144, t232);
    MUL(pz, qz, t320);

    clear_coord(t540);
    clear_coord(t584);
    clear_coord(t628);

    MUL(t232, t232, t364);
    MUL(t364, t232, t408);
    MUL(t188, t188, t452);
    MUL(t364, t144, t496);
    SCALE(t496, 2, t628);
    MUL(t452, t320, t540);
    SUB(t540, t408, t584);
    SUB(t584, t628, t276);
    MUL(t232, t276, rx);

    clear_coord(t540);
    clear_coord(t584);
    clear_coord(t628);

    SUB(t496, t276, t540);
    MUL(t188, t540, t584);
    MUL(t408, t56, t628);
    SUB(t584, t628, ry);
    MUL(t408, t320, rz);
    return 1;
}
