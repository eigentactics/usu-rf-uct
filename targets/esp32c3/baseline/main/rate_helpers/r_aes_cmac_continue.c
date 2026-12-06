/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t aes_cmac_zero[];

/* Use a separate C identifier so these remain calls to the external symbol. */
extern void *cmac_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef void (*cmac_shift_fn)(const uint8_t *, uint8_t *);
typedef void (*cmac_encrypt_fn)(void *, const uint8_t *, const uint8_t *);
typedef void (*cmac_xor_fn)(uint8_t *, const uint8_t *, const uint8_t *,
                            uint32_t);

enum {
    CMAC_SHIFT = 800 / 4,
    CMAC_ENCRYPT = 804 / 4,
    CMAC_XOR = 808 / 4
};

static uint32_t cmac_load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static const uint8_t *cmac_load_ptr(const uint8_t *p)
{
    return (const uint8_t *)(uintptr_t)cmac_load_le32(p);
}

/* The machine entry point reads a1 as well as the context in a0.
   Name that live-in explicitly in C while retaining the external symbol. */
uint32_t cmac_continue_entry(void *, const uint8_t *)
    __asm__("r_aes_cmac_continue");

uint32_t cmac_continue_entry(void *context, const uint8_t *result)
{
    uint8_t *ctx = context;
    uint8_t *chain = ctx + 32;
    unsigned step = ctx[51];

    if (step < ctx[50]) {
        unsigned length = (unsigned)ctx[48] | ((unsigned)ctx[49] << 8);
        uintptr_t input = cmac_load_le32(ctx + 24);
        input += (uintptr_t)length - (uintptr_t)(16u * step);

        ((cmac_xor_fn)r_modules_funcs_p[CMAC_XOR])(
            chain, result, (const uint8_t *)input, 16);
        ((cmac_encrypt_fn)r_modules_funcs_p[CMAC_ENCRYPT])(
            context, cmac_load_ptr(ctx + 28), chain);
        ctx[51] = (uint8_t)(ctx[51] + 1u);
        return 0;
    }

    if (step <= 253u) {
        ctx[51] = 254;
        cmac_memcpy(chain, result, 16);
        ((cmac_encrypt_fn)r_modules_funcs_p[CMAC_ENCRYPT])(
            context, cmac_load_ptr(ctx + 28), aes_cmac_zero);
        return 0;
    }

    if (step == 255u)
        return 1;

    _Alignas(16) uint8_t subkey[16];
    _Alignas(16) uint8_t block[16];

    ctx[51] = 255;
    unsigned remainder = ctx[48] & 15u;
    unsigned carry = result[15] >> 7;
    ((cmac_shift_fn)r_modules_funcs_p[CMAC_SHIFT])(result, subkey);
    if (carry)
        subkey[0] ^= 0x87u;

    if (remainder == 0 && ctx[50] != 0) {
        cmac_memcpy(block, cmac_load_ptr(ctx + 24), 16);
    } else {
        carry = subkey[15] >> 7;
        ((cmac_shift_fn)r_modules_funcs_p[CMAC_SHIFT])(subkey, subkey);
        if (carry)
            subkey[0] ^= 0x87u;

        for (unsigned i = 0; i < 16; ++i) {
            if (i < remainder)
                block[16u - remainder + i] = cmac_load_ptr(ctx + 24)[i];
            else if (i == remainder)
                block[15u - remainder] = 0x80u;
            else
                block[15u - i] = 0;
        }
    }

    ((cmac_xor_fn)r_modules_funcs_p[CMAC_XOR])(block, block, subkey, 16);
    ((cmac_xor_fn)r_modules_funcs_p[CMAC_XOR])(chain, block, chain, 16);
    ((cmac_encrypt_fn)r_modules_funcs_p[CMAC_ENCRYPT])(
        context, cmac_load_ptr(ctx + 28), chain);
    return 0;
}
