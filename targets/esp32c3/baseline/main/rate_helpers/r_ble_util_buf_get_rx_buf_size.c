/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;

uint32_t r_ble_util_buf_get_rx_buf_size(void)
{
    const unsigned char *env = p_ble_util_buf_env;
    return *(const uint16_t *)(env + 440);
}
