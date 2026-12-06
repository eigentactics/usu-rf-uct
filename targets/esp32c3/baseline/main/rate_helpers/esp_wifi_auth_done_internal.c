/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void cnx_auth_done(void);

int esp_wifi_auth_done_internal(void)
{
    cnx_auth_done();
    return 1;
}
