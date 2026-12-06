/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ets_backup_dma_copy(uint32_t, uint32_t, uint32_t, uint32_t);

void wdev_bank_store(uint32_t first, uint32_t second, uint32_t third)
{
    ets_backup_dma_copy(second, first, third, 1u);
}
