/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t btdm_set_cca_sw_intr(uint32_t, uint32_t, uint32_t);

uint32_t r_btdm_config_cca_sw(uint32_t enable, uint32_t low_field,
                             uint32_t high_field)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031360);
    const uint32_t clear_bit11 = UINT32_C(0xfffff7ff);
    uint32_t value = *reg;

    value = (value & UINT32_C(0xfffff000))
          | (low_field & UINT32_C(0x0f))
          | ((high_field & UINT32_C(0x7f)) << 4)
          | ((enable & UINT32_C(1)) << 11);
    value = (value & UINT32_C(0xe00fffff))
          | ((enable & UINT32_C(1)) << 28)
          | UINT32_C(0x04e00000);

    *reg = value;
    *reg = value & clear_bit11;

    return btdm_set_cca_sw_intr(enable, clear_bit11, value);
}
