/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t rwble_intr_handle[];
extern uint8_t bt_bb_intr_handle[];
extern void bt_bb_isr_wrapper(void *);

typedef const uint8_t *(*get_config_fn)(void);
typedef void (*isr_fn)(void *);
typedef uint32_t (*intr_alloc_fn)(uint32_t, uint32_t, isr_fn, void *, void *);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_intc_init(void)
{
    const char *const source = "intc.c"; /* .LC0 was not supplied. */
    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[14])();
    const uint32_t core = config[11];

    if (r_osi_funcs_p[2] == 0)
        ((assert_fn)r_plf_funcs_p[2])(0, source, 218);

    isr_fn ble_isr = (isr_fn)r_plf_funcs_p[36];
    uint32_t status = ((intr_alloc_fn)r_osi_funcs_p[2])(
        core, 8, ble_isr, 0, rwble_intr_handle);
    if (status != 0)
        ((report_fn)r_plf_funcs_p[3])(8, status, source, 222);

    config = ((get_config_fn)r_plf_funcs_p[60])();
    if (config[17] == 0) {
        config = ((get_config_fn)r_plf_funcs_p[60])();
        if (config[25] == 0)
            return (uint32_t)(uintptr_t)config;
    }

    status = ((intr_alloc_fn)r_osi_funcs_p[2])(
        core, 5, bt_bb_isr_wrapper, 0, bt_bb_intr_handle);
    if (status != 0)
        return ((report_fn)r_plf_funcs_p[3])(5, status, source, 228);

    return 0;
}
