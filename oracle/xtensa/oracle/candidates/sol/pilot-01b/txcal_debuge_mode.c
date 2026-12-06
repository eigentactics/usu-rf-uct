/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef void (*PhyFunction)(void);
typedef void (*SetDebugMode)(uint32_t);
typedef void (*SetChannel)(uint32_t, uint32_t);
typedef uint32_t (*GetDcoIndex)(uint32_t);
typedef void (*SetDco)(const uint8_t *);

extern PhyFunction *g_phyFuns;
_Alignas(4) extern uint8_t phy_param[];

uint32_t txcal_debuge_mode(uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg0;
    (void)arg1;
    (void)arg2;
    (void)arg3;

    unsigned int index = phy_param[0x20c];
    uint8_t channel_config = phy_param[14 + index];
    uint16_t channel;
    memcpy(&channel, phy_param + 32 + 2 * index, sizeof channel);

    ((SetDebugMode)g_phyFuns[0x44 / 4])(1);
    g_phyFuns[0x1b0 / 4]();
    ((SetChannel)g_phyFuns[0x1c8 / 4])(channel_config, channel);
    uint16_t dco_index = (uint16_t)((GetDcoIndex)g_phyFuns[0xdc / 4])(channel);
    const uint8_t *dco_entry = phy_param + 292u + 8u * dco_index;
    ((SetDco)g_phyFuns[0x1cc / 4])(dco_entry);

    PhyFunction finish = g_phyFuns[0xe8 / 4];
    finish();
    // The retail body leaves the final slot address in its return register.
    return (uint32_t)(uintptr_t)finish;
}
