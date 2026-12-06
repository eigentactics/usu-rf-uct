/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

extern void txcal_debuge_mode(void);
extern void set_channel_rfpll_freq(uint32_t, uint32_t, uint32_t);
extern void pwdet_ref_code(uint32_t);
extern void tx_pwctrl_init_cal(uint32_t, uint8_t *, uint8_t *, uint8_t *);
extern uint32_t txcal_work_mode(void);

typedef uint32_t phy_word_t __attribute__((__may_alias__));
typedef void (*phy_init_slot_t)(uint8_t *, uint32_t);

static uint32_t tx_pwctrl_init_impl(uint32_t)
    __asm__("tx_pwctrl_init_impl") __attribute__((__used__, __noinline__));

static uint32_t tx_pwctrl_init_impl(uint32_t incoming_a0)
{
    phy_word_t *const flags = (phy_word_t *)(void *)&phy_param.param_flag;
    const uint32_t initialized = UINT32_C(1) << 20;

    if ((*flags & initialized) != 0)
        return incoming_a0;

    txcal_debuge_mode();
    set_channel_rfpll_freq(1, phy_param.init_data_param[1], 0);
    ((phy_init_slot_t)g_phyFuns->set_txcap_reg)(phy_param.cct[0], 1);

    pwdet_ref_code(80);
    PHY_PARAM_BYTES[216] = 80;
    tx_pwctrl_init_cal(0, phy_param.wifi_pwctrl_atten, &phy_param.wifi_cal_power,
                       phy_param.wifi_cal_atten);

    const uint32_t result = txcal_work_mode();
    *flags |= initialized;
    phy_param.channel = 11;
    return result;
}

/* The initialized path returns without changing the incoming a0 register. */
__attribute__((__naked__))
uint32_t tx_pwctrl_init(void)
{
    __asm__("tail tx_pwctrl_init_impl");
}
