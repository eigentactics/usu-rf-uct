/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void r_ble_log_internal_x1(uint32_t code, void *msg);
extern uintptr_t r_ke_free(void *msg);

uintptr_t r_ke_msg_free(void *msg)
{
    r_ble_log_internal_x1(UINT32_C(0x204a0238), msg);
    return r_ke_free(msg);
}
