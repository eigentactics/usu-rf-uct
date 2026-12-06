/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

uint32_t r_ble_util_buf_adv_tx_alloc(void *arg)
{
    typedef void (*critical_fn)(void);
    typedef void *(*list_pop_fn)(void *);
    typedef void (*list_push_fn)(void *, void *);
    typedef uint32_t (*platform_alloc_fn)(uint16_t, void *);

    if ((int32_t)(uintptr_t)arg > 1652)
        return 0;

    ((critical_fn)r_osi_funcs_p[5])();
    void *entry = ((list_pop_fn)r_modules_funcs_p[16])(
        (unsigned char *)p_ble_util_buf_env + 24);
    ((critical_fn)r_osi_funcs_p[6])();

    if (entry == 0)
        return 0;

    const volatile uint16_t *handle =
        (const volatile uint16_t *)((const unsigned char *)entry + 4);

    if (((platform_alloc_fn)r_plf_funcs_p[39])(*handle, arg) == 0)
        return *handle;

    ((critical_fn)r_osi_funcs_p[5])();
    ((list_push_fn)r_modules_funcs_p[17])(
        (unsigned char *)p_ble_util_buf_env + 24, entry);
    ((critical_fn)r_osi_funcs_p[6])();

    return 0;
}
