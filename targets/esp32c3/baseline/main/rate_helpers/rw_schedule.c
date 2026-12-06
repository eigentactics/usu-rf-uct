/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern void *g_waking_sleeping_sem;
extern uint8_t btdm_pwr_state[];

typedef void (*action_fn)(void);
typedef uint32_t (*sem_take_fn)(void *, uint32_t);
typedef uint32_t (*sem_give_fn)(void *);
typedef uint32_t (*result_fn)(void);
typedef uint32_t state_word __attribute__((__may_alias__));

uint32_t rw_schedule(void)
{
    volatile state_word *const power_state =
        (volatile state_word *)(void *)btdm_pwr_state;

    ((action_fn)r_modules_funcs_p[161])();

    uint32_t result =
        ((sem_take_fn)r_osi_funcs_p[13])(g_waking_sleeping_sem, 0);

    if (result != 0) {
        ((action_fn)r_osi_funcs_p[5])();
        ((action_fn)r_modules_funcs_p[174])();
        ((action_fn)r_osi_funcs_p[6])();
        result = ((sem_give_fn)r_osi_funcs_p[14])(g_waking_sleeping_sem);
    }

    if (*power_state != 1)
        return result;

    const volatile uint32_t *const status_reg =
        (const volatile uint32_t *)(uintptr_t)0x60042000u;
    while ((*status_reg & 0x8000u) == 0) {
    }

    action_fn callback = (action_fn)r_osi_funcs_p[39];
    if (callback != 0)
        callback();

    ((action_fn)r_osi_funcs_p[5])();
    if (*power_state == 1)
        *power_state = 2;

    return ((result_fn)r_osi_funcs_p[6])();
}
