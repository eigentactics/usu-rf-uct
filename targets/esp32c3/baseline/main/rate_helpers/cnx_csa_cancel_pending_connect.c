/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void *s_csa_timer_bss;
extern void wifi_log(int, int, int, const char *, ...);

void cnx_csa_cancel_pending_connect(void)
{
    if (s_csa_timer_bss != (void *)0) {
        wifi_log(1, 4, 4, "disconnect during CSA: cancel deferred connect, keep CSA running");
        s_csa_timer_bss = (void *)0;
    }
}
