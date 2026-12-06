/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *gWapiSm;
extern int wapi_sm_set_ap_wapi_ie(void *, uint8_t *, uint32_t);

int wapi_set_ap_wapi_ie(uint8_t *ie, uint32_t len)
{
    return wapi_sm_set_ap_wapi_ie(gWapiSm, ie, len);
}
