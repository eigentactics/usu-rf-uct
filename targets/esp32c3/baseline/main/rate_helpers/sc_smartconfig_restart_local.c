/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern void *SC_TAG;
extern uint8_t SnifGlob[32];
extern uint8_t TouchRestart_ht20_timer[20];

extern uint32_t get_delay_restart_flag(void);
extern void sc_smartconfig_restart(void *);
extern int32_t esp_smartconfig_internal_stop(void);
extern int32_t esp_smartconfig_internal_start(const void *);

typedef void (*timer_arm_fn)(void *, uint32_t, bool);
typedef void (*timer_op_fn)(void *);
typedef void (*timer_setfn_fn)(void *, void *, void *);
typedef void (*log_write_fn)(uint32_t, const char *, const char *, ...);
typedef uint32_t (*log_timestamp_fn)(void);

uint32_t sc_smartconfig_restart_local(void)
{
    if (get_delay_restart_flag() != 0) {
        ((timer_op_fn)g_osi_funcs_p[228 / 4])(TouchRestart_ht20_timer);
        ((timer_op_fn)g_osi_funcs_p[232 / 4])(TouchRestart_ht20_timer);
        ((timer_setfn_fn)g_osi_funcs_p[236 / 4])(
            TouchRestart_ht20_timer, (void *)sc_smartconfig_restart, 0);
        ((timer_arm_fn)g_osi_funcs_p[224 / 4])(
            TouchRestart_ht20_timer, 5000, false);
        return 0;
    }

    (void)esp_smartconfig_internal_stop();

    void **osi = g_osi_funcs_p;
    if (osi != 0) {
        log_write_fn log_write = (log_write_fn)osi[332 / 4];
        if (log_write != 0) {
            const char *tag = SC_TAG;
            uint32_t timestamp = ((log_timestamp_fn)osi[340 / 4])();
            log_write(3, tag, "I (%d) %s: smartconfig restart\n",
                      (int32_t)timestamp, (const char *)SC_TAG);
        }
    }

    _Alignas(8) uint8_t config[8] = { SnifGlob[24] != 0 };
    (void)esp_smartconfig_internal_start(config);
    return 0;
}
