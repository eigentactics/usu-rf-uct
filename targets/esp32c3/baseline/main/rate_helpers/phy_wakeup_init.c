/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"


extern uint32_t ram1_phy_wakeup_init(void);
extern void get_rf_freq_init(void);

typedef uint32_t phy_word_t __attribute__((__may_alias__));
typedef uint32_t (*phy_wakeup_callback_t)(uint32_t);

__attribute__((section(".iram1")))
uint32_t phy_wakeup_init(void)
{
    uint32_t result = ram1_phy_wakeup_init();
    volatile phy_word_t *const flags =
        (volatile phy_word_t *)&phy_param.param_flag;

    if ((*flags & UINT32_C(32)) == 0) {
        get_rf_freq_init();

        struct phy_funcs *table = g_phyFuns;
        uint32_t arg = phy_param.channel;
        phy_wakeup_callback_t callback =
            (phy_wakeup_callback_t)table->write_chan_freq;

        result = callback(arg);
        *flags = *flags | UINT32_C(32);
    }

    return result;
}
