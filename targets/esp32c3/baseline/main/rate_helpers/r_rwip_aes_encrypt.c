/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;

/* Use the symbol's storage directly, not the pointer value stored there. */
extern volatile const uint8_t rwip_priv_opts_bytes[]
    __asm__("sdk_cfg_priv_opts");

/* Keep the external memcpy call rather than expanding it as a builtin. */
extern void *rwip_memcpy(void *, const void *, size_t) __asm__("memcpy");

static uint32_t rwip_load_le32(const volatile uint8_t *p)
{
    uint32_t b1 = p[1];
    uint32_t b0 = p[0];
    uint32_t b2 = p[2];
    uint32_t b3 = p[3];

    return b0 | (b1 << 8) | (b2 << 16) | (b3 << 24);
}

static volatile uint32_t *rwip_aes_reg(uint32_t offset)
{
    return (volatile uint32_t *)(uintptr_t)(0x60031000u + offset);
}

uint32_t r_rwip_aes_encrypt(uint32_t key_addr, uint32_t input_addr)
{
    ((void (*)(uint32_t))r_modules_funcs_p[173])(32u);

    void *dst = ((void *(*)(uint32_t))r_plf_funcs_p[47])(296u);
    rwip_memcpy(dst, (const void *)(uintptr_t)input_addr, 16u);

    uint32_t irq_state = ((uint32_t (*)(void))r_osi_funcs_p[5])();
    const volatile uint8_t *key =
        (const volatile uint8_t *)(uintptr_t)key_addr;

    *rwip_aes_reg(0x0b4u) = rwip_load_le32(key);
    *rwip_aes_reg(0x0b8u) = rwip_load_le32(key + 4);
    *rwip_aes_reg(0x0bcu) = rwip_load_le32(key + 8);
    *rwip_aes_reg(0x0c0u) = rwip_load_le32(key + 12);
    *rwip_aes_reg(0x0c4u) = 296u;

    uint8_t priv_opt = rwip_priv_opts_bytes[0x45u];
    *rwip_aes_reg(0x018u) = 0x80u;
    if (priv_opt != 0u)
        *rwip_aes_reg(0x38cu) = 0x80u;

    *rwip_aes_reg(0x00cu) |= 0x80u;
    *rwip_aes_reg(0x0b0u) |= 1u;

    return ((uint32_t (*)(uint32_t))r_osi_funcs_p[6])(irq_state);
}
