/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

extern void txcal_debuge_mode(void);
extern void set_channel_rfpll_freq(int32_t channel, uint32_t param,
                                   uint32_t mode);
extern uint32_t get_power_atten(uint32_t power, uint32_t gain,
                                uint32_t step, uint32_t param,
                                uint32_t mode);
extern void rfcal_txcap(uint32_t power, uint32_t atten, uint32_t mode,
                        uint8_t *result);
extern uint32_t txcal_work_mode(void);

typedef uint16_t phy_u16 __attribute__((__may_alias__));
typedef uint32_t phy_u32 __attribute__((__may_alias__));
typedef void (*phy_write_field_fn)(uint32_t, uint32_t, uint32_t,
                                   uint32_t, uint32_t, uint32_t);

static uint32_t tx_cap_init_impl(uint32_t entry_a0)
    __attribute__((__used__, __noinline__));

static uint32_t tx_cap_init_impl(uint32_t entry_a0)
{
    static const int8_t channels[] = {1, 6, 11};
    const uint32_t done_mask = UINT32_C(1) << 18;
    phy_u32 *const flags = (phy_u32 *)&phy_param.param_flag;
    const int mode16 = phy_param.cal_mode == 16;
    const uint32_t gain = mode16 ? 120 : 80;
    const uint32_t step = mode16 ? 20 : 40;
    uint8_t atten = 0;

    if ((*flags & done_mask) != 0 || PHY_PARAM_BYTES[516] == 1)
        return entry_a0;

    txcal_debuge_mode();

    for (unsigned i = 0; i < 3; ++i) {
        set_channel_rfpll_freq(channels[i], phy_param.init_data_param[1], 0);

        ((phy_write_field_fn)g_phyFuns->i2c_write_mask)(107, 0, 1, 3, 0, 10);
        ((phy_write_field_fn)g_phyFuns->i2c_write_mask)(107, 0, 2, 3, 0, 13);
        ((phy_write_field_fn)g_phyFuns->i2c_write_mask)(107, 0, 2, 7, 4, 4);

        if (i == 0) {
            atten = (uint8_t)get_power_atten(
                128, gain, step, *(const phy_u16 *)(PHY_PARAM_BYTES + 828), 0);
            PHY_PARAM_BYTES[216] = atten;
        }

        rfcal_txcap(128, atten, 0, phy_param.cct[i]);
    }

    uint32_t result = txcal_work_mode();
    *flags = *flags | done_mask;
    return result;
}

/* The early exits leave the incoming a0 untouched. Pass it to the
   implementation without letting a C prologue overwrite it. */
__attribute__((__naked__))
uint32_t tx_cap_init(void)
{
    __asm__("tail tx_cap_init_impl");
}
