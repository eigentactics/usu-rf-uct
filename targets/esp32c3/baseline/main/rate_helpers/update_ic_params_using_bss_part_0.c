/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

void update_ic_params_using_bss_part0(void)
    __asm__("update_ic_params_using_bss.part.0");

void update_ic_params_using_bss_part0(void)
{
    *(volatile alias_u16 *)&g_ic.sta_security.auth_word = 0;
    *(volatile uint8_t *)&g_ic.sta_security.pairwise_cipher = 0;
    *(volatile uint8_t *)&g_ic.sta_security.group_cipher = 0;
    *(volatile alias_u16 *)&g_ic.sae_pwe_flags = 0;
    *(volatile alias_u32 *)&g_ic.sta_security.pmf_config = 0;
}
