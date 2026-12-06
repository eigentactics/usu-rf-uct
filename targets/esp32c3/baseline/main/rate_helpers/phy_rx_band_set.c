/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"


uint32_t phy_rx_band_set(uint32_t);

typedef uint32_t (*phy_limit_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_write_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

/* The nonzero path reads the incoming a1 despite the one-argument prototype.
   Forward both registers before any compiler-generated code can change them. */
__asm__(
    ".pushsection .text.phy_rx_band_set,\"ax\",@progbits\n"
    ".p2align 2\n"
    ".globl phy_rx_band_set\n"
    ".type phy_rx_band_set, @function\n"
    "phy_rx_band_set:\n"
    "    tail phy_rx_band_set_impl\n"
    ".size phy_rx_band_set, .-phy_rx_band_set\n"
    ".popsection\n"
);

static uint32_t phy_rx_band_set_impl(uint32_t band, uint32_t incoming_a1)
    __asm__("phy_rx_band_set_impl") __attribute__((used, noinline));

static uint32_t phy_rx_band_set_impl(uint32_t band, uint32_t incoming_a1)
{
    uint32_t value = phy_param.rc_wifi[0];
    struct phy_funcs *funs = g_phyFuns;

    if (band != 0) {
        int32_t numerator = ((int32_t)value + 8) * 19;
        int32_t divisor = incoming_a1 > 19u ? 19 : (uint8_t)incoming_a1;
        /* RV32 DIV returns -1 for a zero divisor. */
        int32_t quotient = divisor == 0 ? -1 : numerator / divisor;

        value = (uint8_t)((phy_limit_fn)PHY_FUN(funs, get_data_sat))(
            (uint16_t)(quotient - 8), 60u, 2u);
        funs = g_phyFuns;
    }

    ((phy_write_fn)PHY_FUN(funs, i2c_write))(103u, 1u, 4u, value);

    funs = g_phyFuns;
    if (band == 0)
        value = phy_param.rc_wifi[0];

    return ((phy_write_fn)PHY_FUN(funs, i2c_write))(103u, 1u, 5u, value);
}
