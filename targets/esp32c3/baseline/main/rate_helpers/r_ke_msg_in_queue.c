/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_ke_msg_in_queue(void *param)
{
    const unsigned char *p =
        (const unsigned char *)((uintptr_t)param - 12u);

    /* The result is zero only when the preceding word is UINT32_MAX. */
    return (p[0] & p[1] & p[2] & p[3]) != 0xffu;
}
