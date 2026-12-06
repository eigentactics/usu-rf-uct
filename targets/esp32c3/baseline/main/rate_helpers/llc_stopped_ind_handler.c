/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef void (*assert_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*notify_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*update_fn)(uint32_t, uint32_t);
typedef void (*cleanup_fn)(uint32_t);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t llc_stopped_ind_handler(uint32_t msg_id, uint32_t param,
                                 uint32_t task_id)
{
    (void)msg_id;
    (void)param;

    uint32_t link_id = task_id >> 8;
    uintptr_t env = load_le32(llc_env + 4u * link_id);

    if (env == 0) {
        ((assert_fn)(uintptr_t)r_plf_funcs_p[12 / 4])(
            link_id, 0, "llc_disconnect.c", 386);
    }

    uint32_t reason = *(const uint8_t *)(env + 70u);
    ((notify_fn)(uintptr_t)r_ip_funcs_p[1376 / 4])(link_id, 0, reason);
    ((update_fn)(uintptr_t)r_ip_funcs_p[1628 / 4])(link_id, 0);
    ((cleanup_fn)(uintptr_t)r_ip_funcs_p[1256 / 4])(link_id);

    return 0;
}
