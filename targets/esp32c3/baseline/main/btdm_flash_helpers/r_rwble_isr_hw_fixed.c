/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * .LANCHOR0 is an object-local label, not a public linkage symbol.
 * When compiling this translation unit separately, expose the original
 * storage at .LANCHOR0 through a linker-visible alias named rwble_anchor0.
 * Do not allocate replacement storage for the alias.
 */
extern volatile uint32_t rwble_anchor0[] __asm__("w59_rwble_LANCHOR0");
extern volatile uint32_t g_bt_plf_log_level;

int r_rwble_isr_hw_fixed(uint32_t status)
{
    switch (status) {
    case UINT32_C(0x00200000):
        rwble_anchor0[17] += UINT32_C(1);
        return 0;

    case UINT32_C(0x00400001):
        rwble_anchor0[0] += UINT32_C(1);
        rwble_anchor0[22] += UINT32_C(1);
        return 0;

    default:
        g_bt_plf_log_level = UINT32_C(3);
        return -1;
    }
}
