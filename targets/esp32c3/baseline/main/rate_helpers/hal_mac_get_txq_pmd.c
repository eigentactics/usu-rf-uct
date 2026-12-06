/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "pp/hal_mac.h"

int hal_mac_get_txq_pmd(uint32_t queue, uint32_t *out)
{
    const uint32_t address = WIFI_MAC_TXQ_PMD_REG(queue);
    uint32_t snapshot = *(volatile uint32_t *)(uintptr_t)address;

    /* Preserve the external call rather than allowing an inline copy. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    volatile uint32_t *dest = copy(out, &snapshot, sizeof snapshot);

    uint32_t value = *dest;
    *dest = (value & UINT32_C(0xfe00ffff)) |
            (snapshot & UINT32_C(0x00ff0000));

    return 0;
}
