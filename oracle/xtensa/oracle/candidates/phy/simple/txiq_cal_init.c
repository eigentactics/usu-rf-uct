/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Simplified from candidates/phy/txiq_cal_init.c (eeba3971c): frame-layout workarounds removed: the second attenuation
 * computed before the first call to keep it out of the frame (now computed where it is used). */
/* Written by a Claude subagent (writer batch 5) from the ESP32-S3 retail disassembly of
 * libphy.a .text.txiq_cal_init. */
#include <stdint.h>
extern uint32_t phy_param[];
extern void rfcal_txiq(uint32_t setting, uint32_t dc_arg, uint32_t out_addr, uint32_t iq_arg,
                       uint32_t atten_arg, uint32_t mode);
#define PARAM_U8(off) (((uint8_t *)phy_param)[off])
#define PARAM_ADDR(off) ((uint32_t)((uint8_t *)phy_param + (off)))
#define PARAM_FLAGS (phy_param[0x120 / 4])
void txiq_cal_init(void)
{
    uint16_t dc[4];     /* tx DC result of the mode-2 calibration */
    int32_t atten;
    int32_t atten2;
    if (PARAM_FLAGS & 0x4000) {
        return;
    }
    atten = (int8_t)PARAM_U8(216);
    if (atten < 0) atten = 0;
    atten = (int16_t)atten;
    rfcal_txiq(0, PARAM_ADDR(0x124), PARAM_ADDR(0x14c), 128, atten, 0);
    atten2 = (int16_t)(atten - 20);
    if (atten2 < 0) atten2 = 0;
    rfcal_txiq(0, (uint32_t)dc, PARAM_ADDR(0x162), 128, (int16_t)atten2, 2);
    PARAM_FLAGS |= 0x4000;
}
