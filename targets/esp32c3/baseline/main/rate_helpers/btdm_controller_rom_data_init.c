/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t btdm_controller_rom_data_init(void)
{
    /* The original returns without changing the incoming value in a0. */
    register uint32_t result __asm__("a0");
    __asm__ volatile ("" : "=r" (result));
    return result;
}
