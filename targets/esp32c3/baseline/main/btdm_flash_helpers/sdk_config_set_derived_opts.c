/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * .LANCHOR4 must name the original configuration storage. If it is local
 * to sdk_config.o, expose an alias at the same address when integrating
 * this translation unit and use that alias in the assembler name below.
 */
extern const volatile uint8_t sdk_config_bytes[] __asm__("w59_sdk_config_LANCHOR4");

extern int ble_txpwr_set_inter(unsigned int, unsigned int, unsigned int);

int sdk_config_set_derived_opts(void)
{
    unsigned int arg2 = sdk_config_bytes[30];
    unsigned int arg1 = sdk_config_bytes[13];

    return ble_txpwr_set_inter(0u, arg1, arg2);
}
