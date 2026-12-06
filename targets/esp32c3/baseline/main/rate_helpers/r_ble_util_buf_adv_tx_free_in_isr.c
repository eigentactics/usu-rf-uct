/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_ip_funcs_p;

uint32_t r_ble_util_buf_adv_tx_free_in_isr(uint32_t buffer)
{
    uint32_t (*free_fn)(uint32_t, uint32_t);

    memcpy(&free_fn, &r_ip_funcs_p[462], sizeof free_fn);
    return free_fn(1u, buffer);
}
