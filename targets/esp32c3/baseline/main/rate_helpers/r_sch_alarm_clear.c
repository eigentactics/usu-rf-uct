/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_alarm_env[];
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

static uint32_t alarm_head_word(void)
{
    return (uint32_t)sch_alarm_env[0]
         | ((uint32_t)sch_alarm_env[1] << 8)
         | ((uint32_t)sch_alarm_env[2] << 16)
         | ((uint32_t)sch_alarm_env[3] << 24);
}

uint32_t r_sch_alarm_clear(void *alarm)
{
    uint32_t result;

    ((void (*)(void *))r_osi_funcs_p[5])(alarm);

    uint32_t head = alarm_head_word();
    void **modules = r_modules_funcs_p;

    if (head == (uint32_t)(uintptr_t)alarm) {
        ((void (*)(void *))modules[16])(sch_alarm_env);
        if (alarm_head_word() != 0)
            ((void (*)(uint32_t))r_ip_funcs_p[450])(0);
        result = 0;
    } else {
        uint32_t extracted =
            ((uint32_t (*)(void *, void *))modules[7])(sch_alarm_env, alarm);
        result = ((extracted ^ UINT32_C(1)) << 1) & UINT32_C(0xff);
    }

    ((void (*)(uint32_t))r_osi_funcs_p[6])(result);
    return result;
}
