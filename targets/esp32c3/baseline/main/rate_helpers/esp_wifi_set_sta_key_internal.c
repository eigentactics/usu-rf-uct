/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int esp_wifi_get_sta_hw_key_idx_internal(uint32_t, uint32_t);
extern int ppInstallKey(int, uint8_t *, int, int, uint8_t *, size_t,
                        uint8_t *, size_t, int);

int esp_wifi_set_sta_key_internal(int alg, uint8_t *addr, int key_idx,
                                  int set_tx, uint8_t *seq, size_t seq_len,
                                  uint8_t *key, size_t key_len, uint32_t flags)
{
    int hw_key_idx = esp_wifi_get_sta_hw_key_idx_internal((uint32_t)key_idx,
                                                         flags);

    if (flags & 0x10u) {
        set_tx = 1;
    } else if (flags & 0x20u) {
        if (flags & 0x01u)
            set_tx = 2;
        else if ((flags & 0x0cu) == 0x04u)
            set_tx = 0;
    }

    return ppInstallKey(alg, addr, key_idx, set_tx, seq, seq_len,
                        key, key_len, hw_key_idx);
}
