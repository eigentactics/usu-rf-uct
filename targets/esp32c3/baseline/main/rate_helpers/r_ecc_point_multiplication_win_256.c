/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t ECC_4Win_Look_up_table[];
extern void **r_modules_funcs_p;

typedef uint16_t halfword __attribute__((__may_alias__));
typedef uint32_t word __attribute__((__may_alias__));

/* Capture the value left in a0 by each RV32 dispatch call. */
typedef uint32_t (*point_add_fn)(void *, void *, void *);
typedef uint32_t (*point_double_fn)(void *, void *);
typedef void *(*copy_fn)(void *, const void *, size_t);

enum {
    COORD_STRIDE = 44,
    POINT_STRIDE = 132,
    ACCUMULATOR = 8,
    PRECOMPUTE_POINT = 140,
    SCALAR = 274,
    STEP = 322,
    MODE = 324,
    TABLE = 328,
    POINT_ADD_SLOT = 904 / 4,
    POINT_DOUBLE_SLOT = 908 / 4
};

static uint16_t load_halfword(const uint8_t *p)
{
    return *(const halfword *)p;
}

static void store_halfword(uint8_t *p, uint16_t value)
{
    *(halfword *)p = value;
}

static uint8_t *load_table(const uint8_t *ctx)
{
    return (uint8_t *)(uintptr_t)*(const word *)(ctx + TABLE);
}

static uint32_t copy_point(uint8_t *dst, const uint8_t *src)
{
    /* Keep all three memcpy calls, including their position relative
       to the two word stores for each coordinate. */
    copy_fn volatile copy = memcpy;
    void *result = NULL;

    for (unsigned i = 0; i < 3; ++i) {
        result = copy(dst, src, 34);
        *(word *)(dst + 36) = *(const word *)(src + 36);
        *(word *)(dst + 40) = *(const word *)(src + 40);
        dst += COORD_STRIDE;
        src += COORD_STRIDE;
    }
    return (uint32_t)(uintptr_t)result;
}

uint32_t r_ecc_point_multiplication_win_256(void *arg)
{
    uint8_t *ctx = arg;
    uint8_t mode = ctx[MODE];
    uint16_t step = load_halfword(ctx + STEP);
    uint32_t result = (uint32_t)(uintptr_t)arg;
    _Alignas(4) uint8_t scratch[2 * POINT_STRIDE];
    uint8_t *out = scratch + POINT_STRIDE;

    if (mode == 1 || mode == 2) {
        uint8_t *table = mode == 1 ? ECC_4Win_Look_up_table : load_table(ctx);
        uint8_t *acc = ctx + ACCUMULATOR;
        unsigned digit = 0;

        for (int top = 63; top <= 255; top += 64) {
            int limb = (top - (int)step) / 16;
            uint16_t bits = load_halfword(ctx + (SCALAR + 2 * limb));
            digit = (digit << 1) | ((bits >> (step & 15u)) & 1u);
        }

        if (digit != 0) {
            copy_point(scratch, table + (digit - 1) * POINT_STRIDE);
            ((point_add_fn)r_modules_funcs_p[POINT_ADD_SLOT])(scratch, acc, out);
            result = copy_point(acc, out);
        }

        if (load_halfword(ctx + STEP) == 0) {
            *(word *)(ctx + 4) = 0;
        } else {
            ((point_double_fn)r_modules_funcs_p[POINT_DOUBLE_SLOT])(acc, out);
            result = copy_point(acc, out);
            store_halfword(ctx + STEP,
                           (uint16_t)(load_halfword(ctx + STEP) - 1));
        }
        return result;
    }

    if (mode == 3) {
        uint8_t *point = ctx + PRECOMPUTE_POINT;
        ((point_double_fn)r_modules_funcs_p[POINT_DOUBLE_SLOT])(point, scratch);
        result = copy_point(point, scratch);

        step = (uint16_t)(load_halfword(ctx + STEP) + 1);
        store_halfword(ctx + STEP, step);

        switch (step) {
        case 64:
            result = copy_point(load_table(ctx) + POINT_STRIDE, point);
            break;
        case 128:
            result = copy_point(load_table(ctx) + 3 * POINT_STRIDE, point);
            break;
        case 192:
            result = copy_point(load_table(ctx) + 7 * POINT_STRIDE, point);
            ctx[MODE] = 4;
            store_halfword(ctx + STEP, 3);
            break;
        }
        return result;
    }

    if (mode == 4) {
        unsigned lhs, rhs, dst;
        uint16_t next;

        switch (step) {
        case 3:
            lhs = 0; rhs = 1; dst = 2; next = 5;
            break;
        case 5:
            lhs = 0; rhs = 3; dst = 4; next = 6;
            break;
        case 6:
            lhs = 1; rhs = 3; dst = 5; next = 7;
            break;
        case 7:
            lhs = 0; rhs = 5; dst = 6; next = 9;
            break;
        default:
            if (step < 9 || step > 15)
                return result;
            lhs = 7;
            rhs = step - 9;
            dst = step - 1;
            next = 0;
            break;
        }

        point_add_fn add = (point_add_fn)r_modules_funcs_p[POINT_ADD_SLOT];
        uint8_t *table = load_table(ctx);
        result = add(table + lhs * POINT_STRIDE,
                     table + rhs * POINT_STRIDE,
                     table + dst * POINT_STRIDE);

        if (next == 0) {
            step = load_halfword(ctx + STEP);
            if (step == 15) {
                ctx[MODE] = 2;
                next = 63;
            } else {
                next = (uint16_t)(step + 1);
            }
        }
        store_halfword(ctx + STEP, next);
    }

    return result;
}
