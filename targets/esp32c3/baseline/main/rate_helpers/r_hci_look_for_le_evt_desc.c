/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t hci_evt_le_desc_tab[160];

uint32_t r_hci_look_for_le_evt_desc(uint32_t event_code)
{
    for (uint32_t offset = 0; offset < sizeof hci_evt_le_desc_tab; offset += 8) {
        if (hci_evt_le_desc_tab[offset] == event_code)
            return (uint32_t)(uintptr_t)&hci_evt_le_desc_tab[offset];
    }

    return 0;
}
