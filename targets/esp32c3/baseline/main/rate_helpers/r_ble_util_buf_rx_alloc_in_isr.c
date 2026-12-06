/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef void (*osi_hook_t)(void);
typedef const unsigned char *(*list_pop_t)(void *);
typedef uint32_t (*plf_lookup_t)(uint32_t);
typedef void (*plf_report_t)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_ble_util_buf_rx_alloc_in_isr(void)
{
    ((osi_hook_t)r_osi_funcs_p[5])();

    void *list = (unsigned char *)p_ble_util_buf_env + 8;
    const unsigned char *node = ((list_pop_t)r_modules_funcs_p[16])(list);

    ((osi_hook_t)r_osi_funcs_p[6])();

    if (node == 0)
        return 0;

    uint32_t value = (uint32_t)node[4] | ((uint32_t)node[5] << 8);

    if (((plf_lookup_t)r_plf_funcs_p[47])(value) == 0) {
        void **table = r_plf_funcs_p;
        plf_report_t report = (plf_report_t)table[3];
        uint32_t result = ((plf_lookup_t)table[47])(value);
        report(value, result, "ble_util_buf.c", 325);
    }

    return value;
}
