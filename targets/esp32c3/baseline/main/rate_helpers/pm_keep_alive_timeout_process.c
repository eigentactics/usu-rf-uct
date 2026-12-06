/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_pm[584];
extern uint32_t pm_enable_keep_alive_timer(void);
extern void pm_go_to_wake(uint32_t, uint32_t);
extern void pm_dream(uint32_t);
extern void pm_send_nullfunc(uint32_t);

/* The original tail call exposes whatever wifi_log leaves in RV32 a0,
   even though wifi_log is normally declared void. */
extern uint32_t wifi_log_a0(unsigned, unsigned, unsigned, const char *, ...)
    __asm__("wifi_log");

typedef uint32_t pm_word_t __attribute__((__may_alias__));

uint32_t pm_keep_alive_timeout_process(void)
{
    uint32_t result = pm_enable_keep_alive_timer();
    volatile uint8_t *pm = g_pm;
    uint8_t flag14 = pm[14];
    uint8_t flag15 = pm[15];

    if (flag15 == 0) {
        pm[288] = 1;
        pm[488] = 1;
        pm[576] = 1;
        return result;
    }

    if (flag14 == 0 || pm[16] != 0 || pm[488] != 0)
        return result;

    pm[488] = 1;
    if (*(const volatile pm_word_t *)(pm + 36) == 0) {
        pm_go_to_wake(0, 0);
    } else if (pm[1] == 0) {
        pm_send_nullfunc(0);
    } else {
        pm_dream(0);
        pm_send_nullfunc(1);
    }

    return wifi_log_a0(6, 0x1000, 4, "sending keep alive frame");
}
