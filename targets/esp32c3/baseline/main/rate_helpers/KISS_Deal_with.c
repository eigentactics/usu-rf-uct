/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t AK_Group_bssid[6];
extern void *pAkTrans;
extern void *pAkDiret;
extern uint32_t KISS_Deal_with_ht20(uint8_t *, void *);

uint32_t KISS_Deal_with(uint8_t *frame, uint32_t mode)
{
    int8_t first = (int8_t)frame[0];

    /* The early return leaves the incoming frame address in a0. */
    if (first < -84 || mode != 2)
        return (uint32_t)(uintptr_t)frame;

    if (memcmp(frame + 52, AK_Group_bssid, 6) == 0)
        return KISS_Deal_with_ht20(frame, pAkTrans);

    return KISS_Deal_with_ht20(frame, pAkDiret);
}
