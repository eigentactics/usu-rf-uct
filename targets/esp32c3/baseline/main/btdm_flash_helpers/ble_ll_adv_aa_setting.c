/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind this reference to the original .LANCHOR0 storage. If lld_adv.o
 * remains a separate object, its local anchor must be exposed at link time.
 */
extern volatile uint16_t adv_anchor[] __asm__("w59_lld_adv_LANCHOR0");

int ble_ll_adv_aa_setting(uint32_t first, uint32_t second)
{
    if (first == 0 || second == 0)
        return 1;

    adv_anchor[8] = (uint16_t)first;   /* Byte offset 16. */
    adv_anchor[9] = (uint16_t)second;  /* Byte offset 18. */
    return 0;
}
