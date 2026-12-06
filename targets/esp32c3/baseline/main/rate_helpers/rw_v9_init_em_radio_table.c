/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t init_radio_table(uint32_t incoming_a0)
    __asm__("rw_v9_init_em_radio_table_impl") __attribute__((used, noinline));

static uint32_t init_radio_table(uint32_t incoming_a0)
{
    volatile uint32_t *const table =
        (volatile uint32_t *)(uintptr_t)0x3fcd0000u;
    volatile uint32_t *const reg0 =
        (volatile uint32_t *)(uintptr_t)0x60031078u;
    volatile uint32_t *const reg1 =
        (volatile uint32_t *)(uintptr_t)0x60031478u;

    for (uint32_t i = 0; i < 10; ++i)
        table[i] = 0x06040200u + i * 0x08080808u;

    for (uint32_t i = 0; i < 9; ++i)
        table[10 + i] = 0x07050301u + i * 0x08080808u;

    table[19] = 0x004d4b49u;

    *reg0 &= 0xffff0000u;
    *reg1 &= 0xffff0000u;

    return incoming_a0;
}

/* The original leaves a0 unchanged, so forward it as the helper's argument. */
__attribute__((naked))
uint32_t rw_v9_init_em_radio_table(void)
{
    __asm__("tail rw_v9_init_em_radio_table_impl");
}
