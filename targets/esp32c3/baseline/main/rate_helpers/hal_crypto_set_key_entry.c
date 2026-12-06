/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdlib.h>

#include "pp/hal_mac.h"

extern void **g_osi_funcs_p;
extern void wifi_log(int, int, int, const char *, ...);

void hal_crypto_set_key_entry(int entry, const uint8_t *key,
                              uint32_t key_len, const uint8_t *params)
{
    typedef void *(*malloc_fn)(size_t);

    uint32_t rounded_len = (key_len + 3u) & ~3u;
    const uint8_t *src = key;
    void *allocated = NULL;

    if (((uintptr_t)key & 3u) != 0u) {
        malloc_fn alloc = (malloc_fn)g_osi_funcs_p[360u / 4u];
        allocated = alloc(rounded_len);
        src = allocated;

        if (allocated == NULL) {
            wifi_log(6, 0x2000, 2, "ipencil %s %d\n",
                     "hal_crypto_set_key_entry", 129);
        } else {
            memset(allocated, 0, rounded_len);
            memcpy(allocated, key, key_len);
        }
    }

    if (((uintptr_t)src & 3u) != 0u) {
        wifi_log(6, 0x2000, 2, "ipencil %s %d\n",
                 "hal_crypto_set_key_entry", 133);
    }

    uint32_t word0 = (uint32_t)params[3]
                   | ((uint32_t)params[4] << 8)
                   | ((uint32_t)params[5] << 16)
                   | ((uint32_t)params[6] << 24);
    uint32_t word1 = (uint32_t)params[7] | ((uint32_t)params[8] << 8);

    uint32_t type = params[1];
    if (type == 5u) {
        word1 |= 0x00050000u;
    } else if (type == 9u) {
        word1 |= 0x00140000u;
        if (key_len == 32u)
            word1 |= 0x04000000u;
    } else {
        word1 |= (type & 7u) << 18;
    }

    uint32_t mode = ((word1 & 0x001c0000u) == 0x00040000u)
                  ? 7u : ((entry > 3) ? 3u : 6u);
    uint32_t p2 = params[2];
    uint32_t upper = (((uint32_t)params[0] & 3u) << 8)
                   | (mode << 5)
                   | ((uint32_t)(p2 != 3u) << 11)
                   | (p2 << 14)
                   | ((word1 >> 16) & 0x341fu);
    word1 = (word1 & 0xffffu) | (upper << 16);

    uint32_t offset = (uint32_t)entry * WIFI_MAC_CRYPTO_KEY_ENTRY_SIZE;
    volatile uint32_t *slot_word0 =
        (volatile uint32_t *)(uintptr_t)(WIFI_MAC_CRYPTO_KEY_ENTRY_REG(0) + WIFI_MAC_CRYPTO_KEY_WORD0_OFF + offset);
    volatile uint32_t *slot_word1 =
        (volatile uint32_t *)(uintptr_t)(WIFI_MAC_CRYPTO_KEY_ENTRY_REG(0) + WIFI_MAC_CRYPTO_KEY_WORD1_OFF + offset);
    volatile uint32_t *enabled =
        &WIFI_MAC_REG32(WIFI_MAC_CRYPTO_KEY_VALID_REG);
    volatile uint32_t *slot_key =
        (volatile uint32_t *)(uintptr_t)(WIFI_MAC_CRYPTO_KEY_ENTRY_REG(0) + WIFI_MAC_CRYPTO_KEY_DATA_OFF + offset);

    *slot_word0 = word0;
    *slot_word1 = word1;
    uint32_t enabled_bits = *enabled;
    *enabled = enabled_bits | (1u << ((uint32_t)entry & 31u));

    /* The original uses memcpy for the bulk key write. */
    memcpy((void *)slot_key, src, rounded_len);
    if (src != key)
        free(allocated);
}
