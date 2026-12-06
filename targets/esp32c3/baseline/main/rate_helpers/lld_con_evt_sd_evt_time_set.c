/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;

typedef uint8_t *env_ptr_t __attribute__((__may_alias__));
typedef uint16_t env_halfword_t __attribute__((__may_alias__));

uint32_t lld_con_evt_sd_evt_time_set(uint32_t link_id, uint32_t event_time,
                                    uint32_t sd_time)
{
    if (event_time == 0 || sd_time == 0)
        return 2;

    ((void (*)(void))r_osi_funcs_p[20 / 4])();

    uint8_t *env = *(const env_ptr_t *)(lld_con_env + (link_id << 2));
    uint32_t result = 2;

    if (env != 0) {
        *(volatile env_halfword_t *)(env + 118) = (uint16_t)sd_time;
        *(volatile env_halfword_t *)(env + 120) = (uint16_t)event_time;

        ((void (*)(uint32_t))r_ip_funcs_p[844 / 4])(link_id);
        ((void (*)(uint32_t, uint32_t))r_ip_funcs_p[1508 / 4])(link_id, 0);
        result = 0;
    }

    ((void (*)(void))r_osi_funcs_p[24 / 4])();
    return result;
}
