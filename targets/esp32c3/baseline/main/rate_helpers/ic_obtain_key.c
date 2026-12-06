/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

extern uint32_t hal_crypto_is_key_valid(uint32_t);
extern int ic_get_key(uint8_t *, uint32_t *, uint32_t *, uint8_t *,
                      uint32_t, uint32_t, uint32_t);

uint32_t ic_obtain_key(uint32_t expected_type, uint32_t expected_value,
                      uint32_t expected_mode, uint8_t *expected_addr,
                      uint32_t arg4, uint32_t arg5)
{
    uint8_t type = 2;
    uint32_t value = 0;
    uint32_t mode = 3;
    uint8_t addr[6] = {0};
    const uint32_t last_arg = (uint8_t)arg5;

    for (uint32_t slot = 4; slot < 25; ++slot) {
        uint32_t valid = hal_crypto_is_key_valid(slot);
        if (valid == 0)
            continue;

        (void)ic_get_key(&type, &value, &mode, addr, slot, arg4, last_arg);

        if (type == expected_type &&
            value == expected_value &&
            mode == expected_mode &&
            memcmp(addr, expected_addr, sizeof addr) == 0)
            return valid;
    }

    return 0;
}
