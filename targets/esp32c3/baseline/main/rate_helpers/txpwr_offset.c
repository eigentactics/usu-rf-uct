/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"
extern uint32_t phy_get_vdd33(void);

typedef uint32_t phy_word_t __attribute__((__may_alias__));
typedef uint32_t (*phy_slot70_fn)(uint32_t, uint32_t);

static uint32_t txpwr_offset_impl(uint32_t incoming_a0)
    __asm__("txpwr_offset_impl") __attribute__((__used__, __noinline__));

static uint32_t txpwr_offset_impl(uint32_t incoming_a0)
{
    volatile phy_word_t *const flags =
        (volatile phy_word_t *)&phy_param.param_flag;
    volatile phy_word_t *const result =
        (volatile phy_word_t *)(PHY_PARAM_BYTES + 512);
    const uint32_t done = UINT32_C(0x00400000);

    if ((*flags & done) != 0)
        return incoming_a0;

    uint32_t voltage = phy_get_vdd33();
    uint32_t return_a0 = voltage;
    uint32_t offset = 0;

    if (voltage <= UINT32_C(0x0ce3)) {
        phy_slot70_fn call = (phy_slot70_fn)g_phyFuns->linear_to_db;
        uint32_t first = call(voltage, 3);

        call = (phy_slot70_fn)g_phyFuns->linear_to_db;
        return_a0 = call(UINT32_C(0x0ce4), 3);

        uint32_t low = ((first - return_a0) << 1) & UINT32_C(0xff);
        int32_t signed_byte = (int32_t)(low ^ UINT32_C(0x80)) - 128;
        offset = (uint8_t)((signed_byte + 2) >> 2);
    }

    *result = (voltage << 16) | (offset << 8);
    *flags = *flags | done;
    return return_a0;
}

/* The already-done path returns the incoming a0 register unchanged. */
__attribute__((__naked__))
uint32_t txpwr_offset(void)
{
    __asm__("tail txpwr_offset_impl");
}
