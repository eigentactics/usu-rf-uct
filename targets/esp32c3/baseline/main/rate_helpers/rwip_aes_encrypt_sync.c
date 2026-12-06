/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t w56_rwip_enc_in_buf[];
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;

/* Keep the copies as calls to the external memcpy symbol. */
extern void *rwip_external_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

typedef uint32_t rwip_alias_word __attribute__((__may_alias__));
typedef void (*rwip_module_enter_fn)(uint32_t);
typedef uint32_t (*rwip_module_leave_fn)(uint32_t);
typedef void *(*rwip_exchange_addr_fn)(uint32_t);
typedef void (*rwip_osi_hook_fn)(void);

static uint32_t rwip_load_key_word(const volatile uint8_t *p)
{
    uint32_t b1 = p[1];
    uint32_t b0 = p[0];
    uint32_t b2 = p[2];
    uint32_t b3 = p[3];

    return b0 | (b1 << 8) | (b2 << 16) | (b3 << 24);
}

static volatile uint32_t *rwip_reg(uint32_t offset)
{
    return (volatile uint32_t *)(uintptr_t)(UINT32_C(0x60031000) + offset);
}

uint32_t rwip_aes_encrypt_sync(uint32_t key_addr, uint32_t input_addr,
                              uint32_t length, uint32_t output_addr)
{
    volatile rwip_alias_word *staging =
        (volatile rwip_alias_word *)(void *)w56_rwip_enc_in_buf;
    const volatile uint8_t *key =
        (const volatile uint8_t *)(uintptr_t)key_addr;
    void *exchange;

    staging[0] = 0;
    staging[1] = 0;
    staging[2] = 0;
    staging[3] = 0;
    rwip_external_memcpy(w56_rwip_enc_in_buf,
                         (const void *)(uintptr_t)input_addr, length);

    ((rwip_module_enter_fn)r_modules_funcs_p[692 / 4])(32);
    exchange = ((rwip_exchange_addr_fn)r_plf_funcs_p[188 / 4])(296);
    rwip_external_memcpy(exchange, w56_rwip_enc_in_buf, 16);
    ((rwip_osi_hook_fn)r_osi_funcs_p[20 / 4])();

    for (uint32_t i = 0; i < 16; i += 4)
        *rwip_reg(0xb4 + i) = rwip_load_key_word(key + i);

    *rwip_reg(0xc4) = 296;
    *rwip_reg(0x0c) &= ~UINT32_C(0x80);
    *rwip_reg(0xb0) |= UINT32_C(1);
    while ((*rwip_reg(0xb0) & UINT32_C(1)) != 0) {
    }

    exchange = ((rwip_exchange_addr_fn)r_plf_funcs_p[188 / 4])(312);
    rwip_external_memcpy((void *)(uintptr_t)output_addr, exchange, length);
    ((rwip_osi_hook_fn)r_osi_funcs_p[24 / 4])();

    return ((rwip_module_leave_fn)r_modules_funcs_p[688 / 4])(32);
}
