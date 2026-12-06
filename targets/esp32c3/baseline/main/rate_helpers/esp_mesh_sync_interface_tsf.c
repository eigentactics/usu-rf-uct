/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t mesh_w51_rx_bcn_count_0;
extern uint64_t hal_get_tsf_time(uint32_t interface_id);
extern void wDev_Mesh_Set_TBTT(uint64_t tbtt);

uint32_t esp_mesh_sync_interface_tsf(uint32_t arg0, uint32_t arg1,
                                     uint32_t arg2, uint32_t arg3)
{
    (void)arg0;

    uint32_t count = mesh_w51_rx_bcn_count_0 + 1u;
    uint32_t delta = 0;

    if ((count & 1023u) != 0u && arg3 == 0u) {
        mesh_w51_rx_bcn_count_0 = count;
    } else {
        mesh_w51_rx_bcn_count_0 = 0;

        uint64_t tsf0 = hal_get_tsf_time(0);
        uint64_t tsf1 = hal_get_tsf_time(1);

        /* Flipping the sign bit gives signed order in an unsigned comparison. */
        const uint64_t sign_bit = UINT64_C(1) << 63;
        if ((tsf1 ^ sign_bit) < (tsf0 ^ sign_bit))
            delta = (uint32_t)(tsf0 - tsf1);
        else
            delta = (uint32_t)(tsf1 - tsf0);
    }

    /* The original threshold comparison treats the low word as signed. */
    if (arg1 == 0u || arg2 != 0u ||
        (delta > 6144u && delta < UINT32_C(0x80000000))) {
        uint64_t now = hal_get_tsf_time(0);
        wDev_Mesh_Set_TBTT(now - UINT64_C(3072));
    }

    return 0;
}
