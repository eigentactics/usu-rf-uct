/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int ic_get_key(uint8_t *, uint32_t *, uint32_t *, uint8_t *,
                      uint32_t, uint32_t, uint32_t);

int esp_wifi_get_key_internal(uint8_t *out0, uint32_t *out1,
                              uint32_t *out2, uint8_t *out_bytes,
                              uint32_t key_type, uint32_t key_index,
                              uint32_t key_flags)
{
    return ic_get_key(out0, out1, out2, out_bytes,
                      key_type, key_index, key_flags);
}
