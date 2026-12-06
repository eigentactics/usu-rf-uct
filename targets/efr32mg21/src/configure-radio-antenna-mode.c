/*
 * Reconstructed EFR32xG21 RAIL antenna configuration adapter.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_1000164f231b986ce24870dfdf64b8a6(const volatile uint8_t *configuration);
extern void sli_rail_7c4474e9c252fd93501bbf7d6298f3d3(uint32_t mode, uint32_t skip_default);

uint32_t sli_rail_d035493dc985426c706a16725f81a4c1(const volatile uint8_t *configuration)
{
    const uint32_t status = sli_rail_1000164f231b986ce24870dfdf64b8a6(configuration);
    sli_rail_7c4474e9c252fd93501bbf7d6298f3d3(configuration[2], 0);
    return status;
}
