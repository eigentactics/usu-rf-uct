/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The link must make the original .LANCHOR2 pointer slot visible to this
 * translation unit. A local symbol in a separate object is not sufficient.
 */
extern volatile uint8_t *volatile ble_log_flag_ptr __asm__("w59_ble_log_LANCHOR2");

uint32_t r_ble_log_reset_buf_index_flag(uint32_t index)
{
    volatile uint8_t *flag = ble_log_flag_ptr;

    if (flag != 0) {
        uint8_t value = *flag;
        uint32_t mask = UINT32_C(1) << (index & UINT32_C(31));
        *flag = (uint8_t)((uint32_t)value & ~mask);
    }

    /* Both original return paths leave a0 unchanged. */
    return index;
}
