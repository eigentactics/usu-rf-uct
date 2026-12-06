/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * This symbol names the existing controller-pointer slot. If .LANCHOR2
 * is local in ble_log.o, expose it to this translation unit at link time
 * without allocating a separate slot.
 */
extern unsigned char *volatile ble_log_ctrl_slot __asm__("w59_ble_log_LANCHOR2");

int r_ble_log_ctrl_level_and_mod(uint32_t level, uint32_t module_mask)
{
    unsigned char *ctrl = ble_log_ctrl_slot;

    if (ctrl == 0)
        return -1;
    if (level > 5u)
        return -2;

    *(volatile unsigned char *)(ctrl + 20) = (unsigned char)level;
    *(volatile uint32_t *)(ctrl + 24) = module_mask;
    return 0;
}
