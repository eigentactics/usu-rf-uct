/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

/* Use a non-builtin name so these remain external memcpy calls. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*continue_fn)(void *, uint32_t);
typedef void (*cmac_fn)(void *, const uint8_t *, const uint8_t *, uint16_t);
typedef void (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*complete_fn)(uint32_t, void *, uint32_t);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t r_aes_k2_continue(void *context, uint32_t result_addr)
{
    uint8_t *ctx = context;
    const void *result = (const void *)(uintptr_t)result_addr;
    uint32_t status = ((continue_fn)r_modules_funcs_p[832 / 4])(
        context, result_addr);

    if (status == 0)
        return 0;

    uint8_t state = ctx[56];
    switch (state) {
    case 0: {
        copy_bytes(ctx + 58, result, 16);
        ((cmac_fn)r_modules_funcs_p[836 / 4])(context, ctx + 58, NULL, 0);

        uint16_t len = (uint16_t)((int)ctx[57] - 16);
        void **modules = r_modules_funcs_p;
        ctx[106] = 1;
        ((cmac_fn)modules[836 / 4])(context, ctx + 58, ctx + 106, len);
        ctx[56] = 1;
        return 0;
    }

    case 1:
    case 2: {
        copy_bytes(ctx + (state == 1 ? 90 : 74), result, 16);
        copy_bytes(ctx + 90 + ctx[57], result, 16);

        void **modules = r_modules_funcs_p;
        uint8_t next = (uint8_t)(state + 1);
        ctx[106] = next;
        ((cmac_fn)modules[836 / 4])(context, ctx + 58, ctx + 106, ctx[57]);
        ctx[56] = next;
        return 0;
    }

    case 3: {
        void *output = copy_bytes(ctx + 58, result, 16);
        ctx[90] &= 0x7f;

        uint32_t callback = load_le32(ctx + 52);
        if (callback != 0)
            ((complete_fn)(uintptr_t)callback)(0, output, load_le32(ctx + 20));
        return status;
    }

    default:
        ((report_fn)r_plf_funcs_p[12 / 4])(state, 0, "aes_k2.c", 187);
        return status;
    }
}
