/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern uint8_t g_adv_delay_dis[];
extern uint8_t adv_adv_data_need_to_set[10];
extern uint8_t adv_scan_rsp_data_need_to_set[10];
extern void **r_ip_funcs_p;
extern void **r_osi_funcs_p;

extern uint32_t r_lld_adv_frm_isr(void *, uint32_t, uint32_t);

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uint32_t __attribute__((__may_alias__)) alias_u32;

typedef uint8_t *(*stats_fn)(void *, uint32_t, uint32_t);
typedef uint32_t (*random_fn)(void);
typedef void (*set_data_fn)(void *, uint32_t, uint32_t, uint32_t, uint32_t);

#define U16_AT(base, offset) (*(alias_u16 *)((base) + (offset)))
#define U32_AT(base, offset) (*(alias_u32 *)((base) + (offset)))

uint32_t r_lld_adv_frm_isr_eco(void *arg, uint32_t param, uint32_t status)
{
    uint32_t index = (uint32_t)(uintptr_t)arg;
    uint8_t *env = (uint8_t *)(uintptr_t)U32_AT(lld_adv_env, index << 2);
    uint32_t saved_interval = 0;
    int apply_delay = 0;

    if (env != 0) {
        apply_delay = U32_AT(env, 100) <= 31u && g_adv_delay_dis[0] == 0;

        if (status == 0) {
            /*
             * LUI a4,0x1 adds 4096 to the table base. The following
             * LW uses -1772, so the net byte offset is 2324, not 276.
             */
            stats_fn get_stats = (stats_fn)r_ip_funcs_p[(0x1000 - 1772) / 4];
            uint8_t *stats = get_stats(arg, param, status);
            if (stats[0] != 0)
                U32_AT(stats, 12) += 1u;
        }

        if (apply_delay) {
            g_adv_delay_dis[0] = 1;
            saved_interval = U32_AT(env, 100);

            random_fn random_word = (random_fn)r_osi_funcs_p[136 / 4];
            uint32_t delay = (random_word() % 9u) << 1;
            if (env[149] != 0) {
                if (delay == 0)
                    delay = 1;
                else if (delay == 16)
                    delay = 15;
            }

            U32_AT(env, 100) = ((U32_AT(env, 100) << 1) + delay) >> 1;
        }
    }

    if (adv_adv_data_need_to_set[index] != 0) {
        uint16_t flags = U16_AT(env, 116);
        if ((flags & 0x14u) != 0x14u) {
            set_data_fn set_adv_data = (set_data_fn)r_ip_funcs_p[380 / 4];
            set_adv_data(arg, env[40], U16_AT(env, 36), 1, 1);
            U16_AT(env, 36) = 0;
            adv_adv_data_need_to_set[index] = 0;
        }
    }

    if (adv_scan_rsp_data_need_to_set[index] != 0) {
        uint16_t flags = U16_AT(env, 116);
        if ((flags & 0x12u) == 0x02u || (flags & 0x14u) == 0x10u) {
            set_data_fn set_scan_rsp = (set_data_fn)r_ip_funcs_p[472 / 4];
            set_scan_rsp(arg, env[42], U16_AT(env, 38), 1, 1);
            U16_AT(env, 38) = 0;
            adv_scan_rsp_data_need_to_set[index] = 0;
        }
    }

    uint32_t result = r_lld_adv_frm_isr(arg, param, status);

    if (apply_delay) {
        g_adv_delay_dis[0] = 0;
        U32_AT(env, 100) = saved_interval;
    }

    return result;
}
