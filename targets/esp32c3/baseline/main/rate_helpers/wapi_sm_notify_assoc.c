/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *gWapiSm;

void wapi_sm_notify_assoc(uint32_t arg)
{
    (void)arg;

    unsigned char *sm = gWapiSm;
    if (sm != 0)
        *(uint32_t *)(sm + 4) = 3;
}
