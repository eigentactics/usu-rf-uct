/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

#define OFF(field) offsetof(struct phy_param, field)

typedef void (*slot120_fn)(int32_t);
typedef void (*slot96_fn)(int32_t, int32_t, uint32_t, uint32_t,
                          uint32_t, uint32_t, uint32_t);
typedef void (*slot208_fn)(uint32_t, uint8_t *, uint8_t *, uint32_t);
typedef uint32_t (*slot140_fn)(int32_t);
typedef uint32_t (*slot276_fn)(uint8_t *, uint32_t);

static inline uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t rom_set_chan_reg_impl(uint32_t entry_a0)
    __asm__("rom_set_chan_reg_impl")
    __attribute__((used, noinline, section(".iram1")));

static uint32_t rom_set_chan_reg_impl(uint32_t entry_a0)
{
    uint8_t *const p = PHY_PARAM_BYTES;
    const uint32_t saved_channel = p[OFF(channel)];

    ((slot120_fn)g_phyFuns->bb_bss_cbw40)((int32_t)(int8_t)p[500]);

    ((slot96_fn)g_phyFuns->spur_coef_cfg)(
        (int32_t)(int8_t)p[OFF(channel)], (int32_t)(int8_t)p[500], 0,
        p[OFF(init_data_param[1])], load_le16(p + 284), load_le16(p + 280), p[282]);

    ((slot208_fn)g_phyFuns->set_rx_comp)(saved_channel, p + 182, p + 185,
                                   p[188]);

    const uint32_t result =
        ((slot140_fn)g_phyFuns->set_noise_floor)((int32_t)(int16_t)load_le16(p + 356));

    if (entry_a0 != 0)
        return ((slot276_fn)g_phyFuns->set_txcap_reg)(p + OFF(cct), p[OFF(channel)]);

    return result;
}

/* The binary uses the incoming a0 even though the public prototype is void. */
__attribute__((naked, section(".iram1")))
uint32_t rom_set_chan_reg(void)
{
    __asm__("tail rom_set_chan_reg_impl");
}
