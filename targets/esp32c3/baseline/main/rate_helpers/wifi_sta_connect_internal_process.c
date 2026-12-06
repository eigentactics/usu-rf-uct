/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int cnx_do_handoff_internal(void *);

int wifi_sta_connect_internal_process(void *arg)
{
    int result = cnx_do_handoff_internal(arg);
    return (result == 1 || result == 4) ? -1 : 0;
}
