/*
 * Reconstructed EFR32xG21 RAIL idle radio request.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern void sli_rail_99f0e717b1ae5f07aeace88464176fa9(uint32_t mode, uint32_t notify);
extern uint8_t sli_rail_a4b57b9485a34098ab089f4c182a3c25(void *rail_handle);

uint32_t sli_rail_499a6fa84e713dbcc15223a1179c1579(uint32_t mode, uint32_t wait, uint32_t notify)
{
    enum { RADIO_IDLE = 1, RADIO_BUSY = 5 };
    sli_rail_99f0e717b1ae5f07aeace88464176fa9(mode, notify);
    do {
        if (sli_rail_a4b57b9485a34098ab089f4c182a3c25(0) == RADIO_IDLE) {
            return 0;
        }
    } while (wait);
    return RADIO_BUSY;
}
