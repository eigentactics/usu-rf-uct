/*
 * Reconstructed EFR32xG21 RAIL TX FIFO dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdbool.h>
#include <stdint.h>

extern uint16_t sli_rail_df21cd846fe2c2c767ed33585799c7e8(void *handle, const uint8_t *data, uint16_t length, bool reset);

uint16_t sl_rail_write_tx_fifo(void *handle, const uint8_t *data, uint16_t length, bool reset)
{
    return sli_rail_df21cd846fe2c2c767ed33585799c7e8(handle, data, length, reset);
}

extern __typeof__(sl_rail_write_tx_fifo) RAIL_WriteTxFifo __attribute__((alias("sl_rail_write_tx_fifo")));
