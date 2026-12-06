/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef void (*osi_hook_fn)(void);
typedef void *(*list_pop_fn)(void *);
typedef void *(*rx_lookup_fn)(uint32_t);
typedef void (*assert_report_fn)(uint32_t, void *, const char *, uint32_t);

uint32_t r_ble_util_buf_rx_alloc(void)
{
    ((osi_hook_fn)r_osi_funcs_p[5])();

    void *list = (unsigned char *)p_ble_util_buf_env + 8;
    void *entry = ((list_pop_fn)r_modules_funcs_p[16])(list);

    ((osi_hook_fn)r_osi_funcs_p[6])();

    if (entry == 0)
        return 0;

    uint32_t offset = *(const uint16_t *)((const unsigned char *)entry + 4);
    if (((rx_lookup_fn)r_plf_funcs_p[47])(offset) == 0) {
        void **platform = r_plf_funcs_p;
        assert_report_fn report = (assert_report_fn)platform[3];
        void *value = ((rx_lookup_fn)platform[47])(offset);
        report(offset, value, "ble_util_buf.c", 278);
    }

    return offset;
}
