/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t rwip_env[];
extern uint8_t btdm_pwr_state[];

typedef uint32_t word32_t __attribute__((__may_alias__));
typedef void (*void_callback_t)(void);
typedef uint64_t (*clock_callback_t)(void);
typedef const volatile uint8_t *(*config_callback_t)(void);
typedef void (*enable_callback_t)(uint32_t);
typedef uint32_t (*finish_callback_t)(uint32_t);

uint32_t __attribute__((section(".iram1.2"))) r_rwip_wakeup_end_hack(void)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x6003100cu;
    const volatile word32_t *const deadlines =
        (const volatile word32_t *)(const void *)rwip_env;
    void_callback_t hook = (void_callback_t)r_osi_funcs_p[41];

    if (hook != 0)
        hook();

    const uint32_t now =
        (uint32_t)((clock_callback_t)r_modules_funcs_p[177])();

    *control &= ~UINT32_C(1);
    ((void_callback_t)r_ip_funcs_p[77])();
    *control |= UINT32_C(0x1188);

    uint32_t deadline = deadlines[0];
    if (deadline != UINT32_MAX) {
        if (((now - deadline) & UINT32_C(0x0fffffff)) >
            UINT32_C(0x07fffffe))
            *control |= UINT32_C(0x400);
        else
            ((void_callback_t)r_modules_funcs_p[180])();
    }

    deadline = deadlines[1];
    if (deadline != UINT32_MAX) {
        if (((now - deadline) & UINT32_C(0x0fffffff)) >
            UINT32_C(0x07fffffe))
            *control |= UINT32_C(0x800);
        else
            ((void_callback_t)r_modules_funcs_p[182])();
    }

    deadline = deadlines[2];
    if (deadline != UINT32_MAX) {
        if (((now - deadline) & UINT32_C(0x0fffffff)) >
            UINT32_C(0x07fffffe))
            *control |= UINT32_C(0x200);
        else
            ((void_callback_t)r_modules_funcs_p[178])();
    }

    const volatile uint8_t *config =
        ((config_callback_t)r_plf_funcs_p[14])();
    if (config[23] == 1) {
        ((void_callback_t)r_plf_funcs_p[54])();
    } else {
        config = ((config_callback_t)r_plf_funcs_p[14])();
        if (config[23] == 0)
            ((void_callback_t)r_modules_funcs_p[35])();
    }

    ((enable_callback_t)r_modules_funcs_p[172])(1);
    *(volatile word32_t *)(void *)btdm_pwr_state = 4;
    return ((finish_callback_t)r_plf_funcs_p[11])(3);
}
