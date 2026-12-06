/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int8_t *chm_get_current_channel(void);
extern void register_chipv7_phy_init_param(void *);
extern void chip_v7_set_chan_misc(int8_t);

int esp_phy_apply_phy_init_data(void *init_data)
{
    int8_t *channel = chm_get_current_channel();

    register_chipv7_phy_init_param(init_data);
    chip_v7_set_chan_misc(*channel);
    return 0;
}
