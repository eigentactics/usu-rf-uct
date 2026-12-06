/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void wifi_log(int, int, int, const char *, ...);
extern void cnx_do_handoff(void);

void cnx_connect_next_ap_timeout_process(void)
{
    wifi_log(1, 4, 4, "Try to connect with next matched AP");
    cnx_do_handoff();
}
