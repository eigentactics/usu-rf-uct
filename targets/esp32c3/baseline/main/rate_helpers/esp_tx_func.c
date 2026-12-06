/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t fcc_mode_sel;
extern uint32_t wifitxout_func(void);
extern uint32_t esp_tx_func_org(void);

uint32_t esp_tx_func(void)
{
    if (fcc_mode_sel == 1)
        return wifitxout_func();

    return esp_tx_func_org();
}
