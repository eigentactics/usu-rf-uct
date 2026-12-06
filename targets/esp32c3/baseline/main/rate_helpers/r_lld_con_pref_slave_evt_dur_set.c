/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t r_lld_con_pref_slave_evt_dur_set(uint32_t link_id,
                                         uint32_t duration,
                                         uint32_t flags)
{
    ((void (*)(void))r_osi_funcs_p[5])();

    uint32_t env_addr =
        *(const alias_u32 *)(lld_con_env + (link_id << 2));
    if (env_addr != 0) {
        uint8_t *env = (uint8_t *)(uintptr_t)env_addr;
        void **ip = r_ip_funcs_p;

        *(volatile alias_u16 *)(env + 116) = (uint16_t)duration;
        ((void (*)(uint32_t))ip[211])(link_id);

        volatile alias_u16 *field = (volatile alias_u16 *)(env + 132);
        uint32_t old = *field;
        *field = (uint16_t)((old & UINT32_C(0xdfff)) | (flags << 13));
    } else {
        ((void (*)(uint32_t, uint32_t, const char *, uint32_t))
             r_plf_funcs_p[3])(link_id, 0, "lld_con.c", UINT32_C(0x129e));
    }

    return ((uint32_t (*)(void))r_osi_funcs_p[6])();
}
