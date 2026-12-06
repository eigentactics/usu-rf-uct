/*
 * Reconstructed EFR32xG21 RAIL protocol timer command.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define PROTIMER_COMMAND (*(volatile uint32_t *)UINT32_C(0xb801c00c))

extern void PTI_AuxdataOutput(uint8_t value);

void sli_rail_4aff3cd2f4ff81ffa9da09f59bb74c75(void)
{
    PTI_AuxdataOutput(0x21);
    PROTIMER_COMMAND = UINT32_C(1) << 16;
}
