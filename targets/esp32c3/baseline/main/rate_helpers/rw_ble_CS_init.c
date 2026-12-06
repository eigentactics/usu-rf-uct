/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rw_le_v9_prep_cs(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t);

#define WORD_AT(address) (*(volatile uint32_t *)(uintptr_t)(address))

static __attribute__((used, noinline)) uint32_t
rw_ble_cs_init_impl(uint32_t mode, uint32_t config, uint32_t arg,
                   uint32_t in_a3, uint32_t in_a4, uint32_t in_a5,
                   uint32_t in_a6, uint32_t in_a7)
{
    uint32_t value = WORD_AT(0x60031120u);
    WORD_AT(0x60031120u) = (value & 0xffffc000u) | (config & 0x3fffu);

    value = WORD_AT(0x60031000u);
    WORD_AT(0x60031000u) = value & 0xffffbfffu;

    uint32_t result = rw_le_v9_prep_cs(
        /* a0-a7 */ 0x3fcd0200u, arg, 1u, 1u, 1u, 0u, 1u, 0u,
        /* sp+0  */ 0u, 0u, 0u, in_a3, in_a4, 0u, 1u, 1u,
        /* sp+32 */ in_a5, in_a6, 0xae69bed2u, 0x00555555u, in_a7, 10u, 0u, 0u,
        /* sp+64 */ 4u, 0u, 0u, 0u, 0u, 0u, 0u, 0u,
        /* sp+96 */ 2u, 1u, 0x3fcd0300u, mode == 1u ? 100u : 5u,
                    mode == 1u ? 200u : 10u, 7u, 0u, 255u,
        /* sp+128 */ 0u, 0xdeadbeefu, 0x0000beefu);

    value = WORD_AT(0x3fcd0214u);
    WORD_AT(0x3fcd0214u) = value & 0xffff00ffu;
    return result;
}

/* The original forwards incoming a3-a7 despite its three-argument prototype. */
__attribute__((naked)) uint32_t
rw_ble_CS_init(uint32_t mode __attribute__((unused)),
               uint32_t config __attribute__((unused)),
               uint32_t arg __attribute__((unused)))
{
    __asm__("tail rw_ble_cs_init_impl");
}
