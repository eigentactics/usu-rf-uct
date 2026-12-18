/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t fcc_mode_sel;
/* Retail tail-calls either callee with a0-a1 untouched, and both read them (argfix batch, 2026-12-17). */
extern uint32_t wifitxout_func(void *args, uint32_t argc);
extern uint32_t esp_tx_func_org(void *args, uint32_t argc);

uint32_t esp_tx_func(void *args, uint32_t argc)
{
    if (fcc_mode_sel == 1)
        return wifitxout_func(args, argc);

    return esp_tx_func_org(args, argc);
}
