/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t ecc_Jacobian_InfinityPoint256[];
extern void **r_modules_funcs_p;

/* Keep the 34-byte copies as calls to the external memcpy symbol. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*compare_fn)(void *, void *);
typedef void (*binary_fn)(void *, void *, void *);
typedef void (*scale_fn)(void *, uint32_t, void *);

#define COMPARE(a, b) \
    (((compare_fn)r_modules_funcs_p[932 / 4])((a), (b)))
#define ADD(a, b, out) \
    (((binary_fn)r_modules_funcs_p[852 / 4])((a), (b), (out)))
#define SUB(a, b, out) \
    (((binary_fn)r_modules_funcs_p[944 / 4])((a), (b), (out)))
#define MUL(a, b, out) \
    (((binary_fn)r_modules_funcs_p[924 / 4])((a), (b), (out)))
#define SCALE(a, n, out) \
    (((scale_fn)r_modules_funcs_p[920 / 4])((a), (n), (out)))

uint32_t r_GF_Jacobian_Point_Double256(void *input, void *output)
{
    unsigned char *x = input;
    unsigned char *y = x + 44;
    unsigned char *z = x + 88;
    unsigned char *out_x = output;
    unsigned char *out_y = out_x + 44;
    unsigned char *out_z = out_x + 88;
    unsigned char *inf = ecc_Jacobian_InfinityPoint256;
    uint32_t t[11][11];

    if ((*(const alias_u32 *)(x + 80) <= 1u &&
         *(const alias_u16 *)(x + 76) == 0u) ||
        (COMPARE(x, inf) == 0u &&
         COMPARE(y, inf + 44) == 0u &&
         COMPARE(z, inf + 88) == 0u)) {
        for (size_t off = 0; off < 132; off += 44) {
            copy_bytes(out_x + off, inf + off, 34);
            /* Bytes 34 and 35 of each coordinate are left untouched. */
            *(alias_u32 *)(out_x + off + 36) =
                *(const alias_u32 *)(inf + off + 36);
            *(alias_u32 *)(out_x + off + 40) =
                *(const alias_u32 *)(inf + off + 40);
        }
        return 0;
    }

    ADD(x, z, t[8]);
    SUB(x, z, t[9]);
    MUL(t[8], t[9], t[10]);
    SCALE(t[10], 3, t[0]);
    MUL(y, z, t[1]);
    MUL(y, t[1], t[10]);
    MUL(x, t[10], t[2]);
    MUL(t[0], t[0], t[9]);
    SCALE(t[2], 8, t[10]);
    SUB(t[9], t[10], t[3]);
    MUL(t[3], t[1], t[10]);
    SCALE(t[10], 2, out_x);
    MUL(y, y, t[5]);
    MUL(t[1], t[1], t[4]);
    MUL(t[5], t[4], t[6]);
    SCALE(t[6], 8, t[7]);
    SCALE(t[2], 4, t[8]);
    SUB(t[8], t[3], t[9]);
    MUL(t[0], t[9], t[10]);
    SUB(t[10], t[7], out_y);
    MUL(t[4], t[1], t[10]);
    SCALE(t[10], 8, out_z);
    return 0;
}
