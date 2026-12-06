/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t sc_get_encode_len(void);

uint32_t sc_get_data_len(void)
{
    uint32_t len = sc_get_encode_len();

    if (len == 0u)
        return 8u;

    return len > 311u ? 303u : len;
}
