/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t AK_Group_bssid[6];
extern uint32_t KISS_Find_channel_trans(uint32_t);
extern uint32_t KISS_Find_channel_direct(uint32_t);

uint32_t KISS_Find_channel(uint32_t frame)
{
    if (memcmp((const void *)(uintptr_t)(frame + 52u),
               AK_Group_bssid, 6) == 0)
        return KISS_Find_channel_trans(frame);

    int result = memcmp((const void *)(uintptr_t)(frame + 64u),
                        AK_Group_bssid, 6);
    if (result == 0)
        return KISS_Find_channel_direct(frame);

    return (uint32_t)result;
}
