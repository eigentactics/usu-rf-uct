/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void cnx_sta_pm_part0(uint8_t *) __asm__("cnx_sta_pm.part.0");
extern void pm_stop(void);
extern void pm_disable_keep_alive_timer(void);

void cnx_sta_pm(int enable, uint8_t *bss)
{
    if (enable != 0) {
        cnx_sta_pm_part0(bss);
    } else {
        pm_stop();
        pm_disable_keep_alive_timer();
    }
}
