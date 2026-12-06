/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t (*assert_error_fn)(uint32_t, const char *, uint32_t);
typedef void (*assert_warning_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*sync_notify_fn)(uint32_t);
typedef uint32_t (*sync_action_fn)(uint32_t, uint32_t);

uint32_t r_lld_sync_evt_canceled_cbk(void *event)
{
    static const char source_file[] = "lld_sync.c";
    uint8_t *evt = event;

    if (evt == 0) {
        return ((assert_error_fn)r_plf_funcs_p[2])(0, source_file, 1308);
    }

    uint32_t state = evt[91];
    if (state != 0) {
        ((assert_warning_fn)r_plf_funcs_p[3])(state, 0, source_file, 1287);
    }

    if (evt[99] == 1) {
        ((sync_notify_fn)r_ip_funcs_p[94])(evt[85]);
        evt[99] = 0;
    }

    state = evt[91];
    void **ip_funcs = r_ip_funcs_p;
    uint32_t sync_id = evt[85];
    if (state == 2) {
        return ((sync_action_fn)ip_funcs[79])(sync_id, 0);
    }

    return ((sync_action_fn)ip_funcs[91])(sync_id, 1);
}
