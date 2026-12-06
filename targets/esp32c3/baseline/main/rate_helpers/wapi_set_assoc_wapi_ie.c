/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *gWapiSm;
extern int wapi_sm_set_assoc_wapi_ie_default(void *, uint8_t *, uint32_t *);
extern void wapi_txcb(void);
extern void ic_register_tx_cb(void (*)(void), unsigned, unsigned);

int wapi_set_assoc_wapi_ie(uint8_t *ie, uint32_t *unused)
{
    uint32_t len = 32;
    (void)unused;

    if (ie == 0)
        return 0;

    if (wapi_sm_set_assoc_wapi_ie_default(gWapiSm, ie, &len) != 0)
        return 0;

    ic_register_tx_cb(wapi_txcb, 16, 1);
    return (uint8_t)len;
}
