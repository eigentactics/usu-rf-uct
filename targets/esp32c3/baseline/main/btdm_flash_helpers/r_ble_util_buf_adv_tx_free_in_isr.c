/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uintptr_t r_misc_free_em_buf_in_isr(uintptr_t pool, uintptr_t buffer);

uintptr_t r_ble_util_buf_adv_tx_free_in_isr(uintptr_t buffer)
{
    return r_misc_free_em_buf_in_isr(1, buffer);
}
