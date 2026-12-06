/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *sdk_cfg_priv_opts;
extern uint32_t f_nvds_del(void);

uint32_t r_nvds_del(void)
{
    /* The flag is at symbol address + 8, not at the stored pointer + 8. */
    const uintptr_t flag_addr = (uintptr_t)&sdk_cfg_priv_opts + 8u;

    if (*(const volatile uint8_t *)flag_addr == 0)
        return 7u;

    return f_nvds_del();
}
