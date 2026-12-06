/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t rwip_priority[];

typedef uint32_t (*platform_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*per_adv_callback_fn)(uint32_t);

uint32_t r_lld_per_adv_evt_canceled_cbk(void *event)
{
    uint8_t *evt = event;

    if (evt == 0) {
        return ((platform_assert_fn)r_plf_funcs_p[2])(0, "lld_per_adv.c", 999);
    }

    if (evt[83] != 0) {
        (void)((platform_assert_fn)r_plf_funcs_p[2])(0, "lld_per_adv.c", 989);
    }

    uint8_t priority = evt[22];
    uint8_t increment = rwip_priority[19];
    uint32_t activity_id = evt[82];
    evt[22] = (uint8_t)(priority + increment);

    return ((per_adv_callback_fn)r_ip_funcs_p[192])(activity_id);
}
