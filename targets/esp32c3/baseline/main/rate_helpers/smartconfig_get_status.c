/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t SnifGlob[32];
extern void *pTouchGlob;
extern void *pAKGuideGlob;
extern void *pAkDiret;
extern void *pAkTrans;

static uint32_t load_le32(const void *address)
{
    const uint8_t *p = address;

    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t smartconfig_get_status(void)
{
    uint32_t mode = load_le32(SnifGlob + 20);

    if (mode > 1 || SnifGlob[17] == 0)
        return 0;

    if (SnifGlob[18] == 1)
        return 4;

    if (SnifGlob[25] == 0)
        return 1;

    if (mode == 0) {
        const uint8_t *touch = pTouchGlob;
        uint32_t first = load_le32(touch);
        uint32_t second = load_le32(touch + 4);
        uint8_t status = (uint8_t)(first > second ? first : second);

        return status <= 2 ? (uint32_t)status + 1 : 0;
    }

    const uint8_t *guide = pAKGuideGlob;
    uint8_t status = 0;

    if (guide[31] == 1)
        status = *(const uint8_t *)pAkDiret;

    if (guide[32] == 1) {
        uint32_t transfer_status = load_le32(pAkTrans);

        if (transfer_status > status)
            status = (uint8_t)transfer_status;
    }

    if (status == 0)
        return 1;
    if (status <= 4)
        return 2;
    return status == 6 ? 3 : 0;
}
