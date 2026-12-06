/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t (*diagnostic_fn)(uint32_t, uint32_t, const char *,
                                  uint32_t);
typedef uint32_t (*timer_set_fn)(uint32_t, uint32_t, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint32_t load_word(uintptr_t address)
{
    return *(const volatile alias_u32 *)address;
}

uint32_t r_llc_proc_timer_pause_set(uint32_t link_id, uint32_t proc_id,
                                    uint32_t pause)
{
    const uintptr_t env_slot = (uintptr_t)llc_env + (link_id << 2);
    const uint32_t initial_env = load_word(env_slot);
    uint32_t result = link_id;

    if (proc_id > 1) {
        diagnostic_fn diagnostic = (diagnostic_fn)r_plf_funcs_p[3];
        result = diagnostic(link_id, proc_id, "llc.c", 651);
    }

    if (initial_env == 0)
        return result;

    const uint32_t env = load_word(env_slot);
    const uint32_t proc_address = load_word((uintptr_t)env + (proc_id << 2));
    if (proc_address == 0)
        return result;

    uint8_t *proc = (uint8_t *)(uintptr_t)proc_address;
    uint32_t state = proc[6];

    switch (state) {
    case 0:
        if (pause != 0)
            proc[6] = 3;
        break;

    case 1:
        if (pause != 0) {
            proc[6] = 2;
            return ((timer_set_fn)r_ip_funcs_p[410])(link_id, proc_id, 0);
        }
        break;

    case 2:
        if (pause == 0) {
            proc[6] = 1;
            return ((timer_set_fn)r_ip_funcs_p[410])(link_id, proc_id, 1);
        }
        break;

    case 3:
        if (pause == 0)
            proc[6] = 0;
        break;

    default:
        return ((diagnostic_fn)r_plf_funcs_p[3])(proc[4], state, "llc.c", 703);
    }

    return result;
}
