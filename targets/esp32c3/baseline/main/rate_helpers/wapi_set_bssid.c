/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *gWapiSm;

void wapi_set_bssid(uint8_t *bssid)
{
    void *sm = gWapiSm;

    if (sm != NULL && bssid != NULL)
        memcpy((unsigned char *)sm + 210, bssid, 6);
}
