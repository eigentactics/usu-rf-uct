/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_pkt_record_en[];
extern uint32_t lld_le_pkt_env[12];
extern void **r_plf_funcs_p;

uint32_t lld_le_pkt_err_en(uint32_t enable)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60031000u;
    typedef const uint8_t *(*get_config_fn)(void);

    *(volatile uint8_t *)lld_pkt_record_en = (uint8_t)enable;

    uint32_t value = *reg;
    *reg = (value & ~(UINT32_C(1) << 9)) | ((enable ^ UINT32_C(1)) << 9);

    uint8_t i = 0;
    for (;;) {
        get_config_fn get_config = (get_config_fn)r_plf_funcs_p[14];
        const uint8_t *config = get_config();

        if (i >= config[13])
            return 0;

        ((volatile uint32_t *)lld_le_pkt_env)[i] = 0;
        ++i;
    }
}
