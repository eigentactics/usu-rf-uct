/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int esp_wifi_get_sta_hw_key_idx_internal(uint32_t, uint32_t);
extern void ic_get_key(uint8_t *, int *, int *, uint8_t *, uint8_t,
                       uint8_t *, uint8_t);

int esp_wifi_get_sta_key_internal(uint8_t *key, int *key_len,
                                  uint8_t *seq, int *key_idx,
                                  uint8_t *addr, size_t addr_len,
                                  uint32_t flags)
{
    int hw_idx = esp_wifi_get_sta_hw_key_idx_internal((uint32_t)*key_idx,
                                                      flags);

    if ((flags & 0x10u) == 0 || hw_idx > 0)
        return -1;

    ic_get_key(key, key_len, key_idx, seq, (uint8_t)hw_idx,
               addr, (uint8_t)addr_len);
    return 0;
}
