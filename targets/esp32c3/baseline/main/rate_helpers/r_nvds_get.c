/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The relocation addresses the symbol itself, not the pointer it holds. */
extern const uint8_t sdk_cfg_priv_opts_bytes[] __asm__("sdk_cfg_priv_opts");
extern uint32_t f_nvds_get(uint32_t, uint32_t, uint32_t);

uint32_t r_nvds_get(uint32_t a0, uint32_t a1, uint32_t a2)
{
    if (sdk_cfg_priv_opts_bytes[8] == 0)
        return 7u;

    return f_nvds_get(a0, a1, a2);
}
