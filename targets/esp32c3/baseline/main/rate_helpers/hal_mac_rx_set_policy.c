/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void hal_mac_set_bssid(uint32_t, const uint8_t *);

int hal_mac_rx_set_policy(uint32_t index, uint32_t policy,
                          uint32_t bssid_policy, uint32_t final_policy)
{
    if (index > 2u)
        return -1;

    volatile uint32_t *reg =
        (volatile uint32_t *)(uintptr_t)(0x600330d8u + 4u * index);
    uint32_t value = *reg;
    if (policy <= 1u)
        value &= ~UINT32_C(0x110);
    else
        value |= UINT32_C(0x110);
    *reg = value;

    if (bssid_policy <= 1u) {
        reg = (volatile uint32_t *)(uintptr_t)(0x60033024u + 8u * index);
        value = *reg;
        if (bssid_policy == 0u)
            value &= ~UINT32_C(0x10000);
        else
            value |= UINT32_C(0x10000);
        *reg = value;
    } else {
        _Alignas(4) uint8_t bssid[6] = {
            0xff, 0xff, 0xff, 0xff, 0xff, 0xff
        };
        hal_mac_set_bssid(index, bssid);
    }

    reg = (volatile uint32_t *)(uintptr_t)(0x60033064u + 8u * index);
    value = *reg;
    if (final_policy == 0u)
        value &= ~UINT32_C(0x10000);
    else
        value |= UINT32_C(0x10000);
    *reg = value;

    return 0;
}
