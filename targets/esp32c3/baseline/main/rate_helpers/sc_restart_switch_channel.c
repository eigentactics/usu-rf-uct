/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void *psni_info;
extern void **g_osi_funcs_p;
extern uint8_t channel_timer[20];
extern void *g_config_data;
extern void sc_channel_timer_cb(void *);

typedef void (*timer_callback_t)(void *);
typedef void (*timer_op_t)(void *);
typedef void (*timer_setfn_t)(void *, timer_callback_t, void *);

/* Keep both calls to the external memset symbol. */
extern void *sc_external_memset(void *, int, size_t) __asm__("memset");

uint32_t sc_restart_switch_channel(void)
{
    ((uint8_t *)psni_info)[0] = 0;

    ((timer_op_t)g_osi_funcs_p[57])(channel_timer);
    ((timer_op_t)g_osi_funcs_p[58])(channel_timer);
    ((timer_setfn_t)g_osi_funcs_p[59])(channel_timer, sc_channel_timer_cb, NULL);
    sc_channel_timer_cb(NULL);

    uint8_t *config = g_config_data;
    config[0] = 0;
    config[20] = 0;
    sc_external_memset(config + 0xa30, 0, 6);
    return (uint32_t)(uintptr_t)sc_external_memset(config + 0xaee, 0, 6);
}
