/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/hal_mac.h"

extern void wifi_log(int, int, int, const char *, ...);

void hal_crypto_get_key_entry(uint32_t index, uint8_t *key,
                              uint32_t key_length, uint8_t *info)
{
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    uint32_t header[2];

    if (((uintptr_t)key & UINT32_C(3)) != 0) {
        wifi_log(6, 0x2000, 2, "ipencil %s %d\n",
                 "hal_crypto_get_key_entry", 200);
    }

    uint32_t address = WIFI_MAC_CRYPTO_KEY_ENTRY_REG(index);
    volatile uint32_t *word0 = (volatile uint32_t *)(uintptr_t)address;
    volatile uint32_t *word1 =
        (volatile uint32_t *)(uintptr_t)(address + WIFI_MAC_CRYPTO_KEY_WORD1_OFF);
    volatile uint32_t *key_words =
        (volatile uint32_t *)(uintptr_t)(address + WIFI_MAC_CRYPTO_KEY_DATA_OFF);

    header[0] = *word0;
    header[1] = *word1;
    copy(info + 3, header, 4);

    uint32_t flags = header[1];
    info[7] = (uint8_t)flags;
    info[8] = (uint8_t)(flags >> 8);
    info[0] = (uint8_t)((flags >> 24) & UINT32_C(3));
    info[2] = (uint8_t)(flags >> 30);

    uint32_t type = flags & UINT32_C(0x001f0000);
    if (type == UINT32_C(0x00050000)) {
        info[1] = 5;
    } else if (type == UINT32_C(0x00140000)) {
        info[1] = 9;
    } else {
        info[1] = (uint8_t)((flags >> 18) & UINT32_C(7));
    }

    /* As in the original, memcpy receives the MMIO payload address directly. */
    copy(key, (const void *)key_words,
         (size_t)((key_length + UINT32_C(3)) & ~UINT32_C(3)));
}
