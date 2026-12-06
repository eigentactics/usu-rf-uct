/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern uint8_t init_param_default[128];

extern uint32_t init_param_read(void);
extern void register_chipv7_phy(uint8_t *, void *, uint32_t);
extern uint32_t flash_init_param_print(uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t phy_init(void)
{
    _Alignas(8) uint8_t calibration[1904];
    uint32_t read_result = 0;

    *(volatile alias_u32 *)(void *)(phy_param + 288) = 0;
    *(volatile uint8_t *)(phy_param + 229) = 0;

    if (*(volatile const uint32_t *)(uintptr_t)0x60004038u == 12u)
        read_result = init_param_read();

    register_chipv7_phy(init_param_default, calibration, 2u);
    return flash_init_param_print(read_result);
}
