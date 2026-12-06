/*
 * Reconstructed EFR32xG21 RAIL assertion reporting.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern volatile uint32_t sli_rail_assert_error_code;
extern volatile uint32_t sli_rail_assert_line_number;
extern void *volatile sli_rail_assert_rail_handle;
extern void *volatile RAIL_ActiveHandle;
extern void sl_railcb_assert_failed(void *handle, uint32_t error, uint32_t line);

void sli_rail_205167ae842e22724c3f35c6430eeddb(uint32_t condition, uint32_t error, uint32_t line)
{
    if (!condition) {
        sli_rail_assert_error_code = error;
        sli_rail_assert_line_number = line;
        sli_rail_assert_rail_handle = RAIL_ActiveHandle;
        sl_railcb_assert_failed(sli_rail_assert_rail_handle, error, line);
    }
}
