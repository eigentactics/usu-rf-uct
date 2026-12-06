/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_ip_funcs_p;

typedef uint32_t env_word_t __attribute__((__may_alias__));
typedef uintptr_t (*get_max_evt_fn)(uint32_t, uint32_t);
typedef void (*update_con_fn)(uint8_t *, uint32_t);
typedef void (*terminate_con_fn)(uint32_t, uint32_t, uint32_t);

uint32_t r_lld_con_terminate_max_evt_update(uint32_t link_id,
                                           uint32_t reset_count)
{
    uint32_t offset = link_id << 2;
    uint8_t *con = (uint8_t *)(uintptr_t)
        *(const env_word_t *)(const void *)(lld_con_env + offset);

    get_max_evt_fn get_max_evt = (get_max_evt_fn)r_ip_funcs_p[583];
    uintptr_t base = get_max_evt(link_id, reset_count);

    if (con == 0)
        return 0;

    uint8_t *entry = (uint8_t *)(base + offset);
    if (entry[2] == 0)
        return 0;

    if (reset_count != 0) {
        entry[3] = 0;
        return 0;
    }

    uint8_t count = (uint8_t)(entry[3] + 1u);
    entry[3] = count;

    if (count <= 5u || con[143] == 2u)
        return 0;

    ((update_con_fn)r_ip_funcs_p[430])(con, 1u);
    ((terminate_con_fn)r_ip_funcs_p[200])(link_id, 1u, 22u);
    return 1;
}
