/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ant_wifitx_cfg(uint32_t, uint32_t);
extern uint32_t ant_bttx_cfg(uint32_t);

uint32_t ant_tx_cfg(uint32_t cfg)
{
    ant_wifitx_cfg(cfg, cfg);
    return ant_bttx_cfg(cfg);
}
