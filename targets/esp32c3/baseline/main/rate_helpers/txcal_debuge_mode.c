/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

/* Byte view bound to the same symbol; a struct-typed view reschedules this body. */
extern uint8_t phy_param_raw[sizeof(struct phy_param)] __asm__("phy_param");

typedef uint32_t (*phy_word_call)(uint32_t);
typedef void (*phy_two_word_call)(uint32_t, uint32_t);
typedef uint32_t (*phy_pointer_call)(uint8_t *);

uint32_t txcal_debuge_mode(uint32_t arg0, uint32_t arg1,
                          uint32_t arg2, uint32_t arg3)
{
    (void)arg0;
    (void)arg1;
    (void)arg2;
    (void)arg3;

    uint32_t index = phy_param_raw[163];
    uint32_t offset = 2u * (index + 16u);
    uint32_t halfword = (uint32_t)phy_param_raw[offset] |
                        ((uint32_t)phy_param_raw[offset + 1u] << 8);
    uint32_t byte = phy_param_raw[index + 14u];

    /* Slots 117 and 63 are entered with a0 left by the preceding call. */
    uint32_t a0 = ((phy_word_call)g_phyFuns->set_txclk_en)(1u);
    (void)((phy_word_call)g_phyFuns->pbus_debugmode)(a0);
    ((phy_two_word_call)g_phyFuns->pbus_xpd_tx_on)(byte, halfword);

    uint32_t group = ((phy_word_call)g_phyFuns->txbbgain_to_index)(halfword);
    /* txdc[4 * group]: one four-entry TXDC group */
    uint32_t entry_offset = offsetof(struct phy_param, txdc) + (group << 3);
    uint8_t *entry = (uint8_t *)((uintptr_t)phy_param_raw + entry_offset);

    a0 = ((phy_pointer_call)g_phyFuns->pbus_set_dco)(entry);
    return ((phy_word_call)g_phyFuns->en_pwdet)(a0);
}
