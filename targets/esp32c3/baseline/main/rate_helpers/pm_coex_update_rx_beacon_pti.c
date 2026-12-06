/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

/* g_osi_funcs_p and g_pm under local names, keeping this body's
   slot-table and byte views. */
extern void **pti_osi_funcs __asm__("g_osi_funcs_p");
extern uint8_t pti_pm[sizeof(struct pm)] __asm__("g_pm");
extern void hal_set_rx_beacon_pti(uint32_t, uint32_t);

uint8_t pm_coex_update_rx_beacon_pti(uint32_t update)
{
    uint8_t pti = 0;

    if (update != 0) {
        typedef void (*pti_callback_t)(uint32_t, uint8_t *);
        pti_callback_t callback = (pti_callback_t)pti_osi_funcs[
            offsetof(struct wifi_osi_funcs, _coex_pti_get) / sizeof(void *)];
        uint32_t mode = pti_pm[offsetof(struct pm, reserved_21f)] != 0 &&
                        pti_pm[offsetof(struct pm, tbtt_period)] != 0 &&
                        pti_pm[offsetof(struct pm, tbtt_index)] != 0;

        callback(mode, &pti);
    }

    hal_set_rx_beacon_pti(pti, pti);
    return pti;
}
