/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t aes_cmac_zero[];
extern void **r_modules_funcs_p;

static void store_le32(uint8_t *dst, uint32_t value)
{
    dst[0] = (uint8_t)value;
    dst[1] = (uint8_t)(value >> 8);
    dst[2] = (uint8_t)(value >> 16);
    dst[3] = (uint8_t)(value >> 24);
}

uint32_t r_aes_cmac_start(void *ctx, uint32_t arg1, uint32_t arg2,
                          uint32_t length)
{
    typedef uint32_t (*module_fn_t)(void *, void *);
    uint8_t *p = ctx;

    p[48] = (uint8_t)length;
    p[49] = (uint8_t)(length >> 8);
    store_le32(p + 28, arg1);
    p[51] = 1;
    store_le32(p + 24, arg2);

    /* Only the low byte of the RV32 arithmetic shift is stored. */
    p[50] = (uint8_t)((length + UINT32_C(15)) >> 4);

    void *block = memcpy(p + 32, aes_cmac_zero, 16);
    module_fn_t start = (module_fn_t)r_modules_funcs_p[832 / 4];
    return start(ctx, block);
}
