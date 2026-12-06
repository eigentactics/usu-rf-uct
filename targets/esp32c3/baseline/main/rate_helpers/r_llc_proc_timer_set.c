/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*timer_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);

static uint32_t load_le32(uintptr_t address)
{
    const unsigned char *p = (const unsigned char *)address;

    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t r_llc_proc_timer_set(uint32_t link_id, uint32_t proc_id,
                              uint32_t enable)
{
    uintptr_t slot = (uintptr_t)llc_env + (link_id << 2);
    uint32_t initial_env = load_le32(slot);
    uint32_t result = link_id;
    uintptr_t proc;
    uint8_t *p;
    uint32_t state;

    if (proc_id > 1) {
        assert_fn report = (assert_fn)r_plf_funcs_p[3];
        result = report(link_id, proc_id, "llc.c", 570);
    }

    if (initial_env == 0)
        return result;

    proc = load_le32((uintptr_t)load_le32(slot) + (proc_id << 2));
    if (proc == 0)
        return result;

    p = (uint8_t *)proc;
    state = p[6];

    switch (state) {
    case 0:
        if (enable == 0)
            return result;
        p[6] = 1;
        break;

    case 1:
        if (enable == 0) {
            timer_fn set_timer = (timer_fn)r_ip_funcs_p[410];
            p[6] = 0;
            return set_timer(link_id, proc_id, 0);
        }
        break;

    case 2:
        if (enable == 0)
            p[6] = 3;
        return result;

    case 3:
        if (enable != 0)
            p[6] = 2;
        return result;

    default: {
        assert_fn report = (assert_fn)r_plf_funcs_p[3];
        return report(p[4], state, "llc.c", 626);
    }
    }

    return ((timer_fn)r_ip_funcs_p[410])(link_id, proc_id, 1);
}
